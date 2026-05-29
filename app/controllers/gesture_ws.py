"""手势控制 WebSocket 服务端 — PeriodicCallback 驱动，无子线程"""
import json, logging, traceback, time
import tornado.websocket, tornado.ioloop
from tornado.ioloop import PeriodicCallback

logger = logging.getLogger(__name__)

# ---- 依赖探测 ----
_GESTURE_OK = False
_cv2 = None
try:
    import cv2 as _cv2
    from gesture_control import create_hands, process_frame, GestureTracker
    _GESTURE_OK = True
    logger.info("手势依赖已就绪 (OpenCV + MediaPipe)")
except ImportError as e:
    logger.warning(f"手势依赖缺失: {e}")

CAMERA_STOPPED = "stopped"
CAMERA_STARTING = "starting"
CAMERA_RUNNING = "running"
CAMERA_ERROR = "error"


def _discover_camera():
    """DirectShow 优先，Default 兜底。返回 (cap, error_msg)"""
    if _cv2 is None:
        return None, "OpenCV 未安装 (pip install opencv-python)"

    tried = []
    backends = [(_cv2.CAP_DSHOW, "DirectShow"), (0, "系统默认")]

    for idx in [0, 1]:
        for backend, name in backends:
            detail = f"摄像头{idx}+{name}"
            try:
                cap = _cv2.VideoCapture(idx, backend)
                if not cap.isOpened():
                    tried.append(f"{detail}: 无法打开设备")
                    try: cap.release()
                    except: pass
                    continue
                ok = any(cap.read()[0] for _ in range(5))
                if not ok:
                    cap.release()
                    tried.append(f"{detail}: 5帧全部读取失败")
                    continue
                ret, frame = cap.read()
                h, w = frame.shape[:2] if ret and frame is not None else (0, 0)
                logger.info(f"摄像头已就绪 ({detail}, {w}x{h})")
                return cap, None
            except Exception as e:
                tried.append(f"{detail}: 异常({e})")

    detail = "; ".join(tried) if tried else "无摄像头设备"
    return None, (
        f"摄像头不可用。已尝试: {detail}。\n"
        f"请检查: 1)摄像头是否已连接 2)Win设置→隐私→摄像头是否允许应用访问 "
        f"3)是否被其他程序占用 4)尝试重启电脑"
    )


class CameraRunner:
    """摄像头运行器 — 在主线程 IOLoop 中通过 PeriodicCallback 驱动"""

    def __init__(self, cap, hands, tracker, on_event, on_state):
        self.cap = cap
        self.hands = hands
        self.tracker = tracker
        self.on_event = on_event    # callable(action, gesture)
        self.on_state = on_state    # callable(action, gesture)
        self._last = {"text": "", "action": ""}
        self._reconnecting = False

    def tick(self):
        """每 33ms 由 PeriodicCallback 调用一次，在主线程执行"""
        try:
            ret, frame = self.cap.read()
            if not ret:
                logger.warning("摄像头断连, 尝试重连...")
                self._reconnecting = True
                self.cap.release()
                cap, err = _discover_camera()
                if cap is None:
                    self.on_state(CAMERA_ERROR, f"摄像头连接丢失: {err}")
                    return
                self.cap = cap
                self.tracker.reset_dynamic()
                self._last = {"text": "", "action": ""}
                self.on_state(CAMERA_RUNNING, "摄像头已重连")
                self._reconnecting = False
                return

            frame, text, action, is_event = process_frame(
                frame, self.hands, self.tracker, draw_landmarks=False
            )

            if is_event:
                self.on_event(action, text)
                self._last = {"text": text, "action": action}
            elif (text, action) != (self._last["text"], self._last["action"]):
                self._last = {"text": text, "action": action}
                self.on_state(action, text)
        except Exception as e:
            logger.error(f"tick 异常: {traceback.format_exc()}")
            self.on_state(CAMERA_ERROR, f"运行异常: {e}")

    def release(self):
        try:
            self.cap.release()
        except Exception:
            pass


class GestureWebSocketHandler(tornado.websocket.WebSocketHandler):
    clients: set = set()
    _runner = None        # CameraRunner 实例
    _pc = None            # PeriodicCallback
    _camera_status = CAMERA_STOPPED
    _status_message = "摄像头未启动"

    def check_xsrf_cookie(self):
        pass

    # ==================== WebSocket 生命周期 ====================

    def open(self):
        if not _GESTURE_OK:
            self.write_message({"type": "fatal", "message": "手势模块未安装 (pip install opencv-python mediapipe==0.10.13 pillow)"})
            self.close()
            return
        self.clients.add(self)
        logger.info(f"Gesture WS 连接, 共 {len(self.clients)} 个客户端")
        self.write_message({"type": "camera_status", "status": self._camera_status, "message": self._status_message})

    def on_close(self):
        self.clients.discard(self)
        logger.info(f"Gesture WS 断开, 剩余 {len(self.clients)} 个")
        if not self.clients:
            self._stop_camera()

    def on_message(self, raw):
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            return
        cmd = data.get("cmd", "")
        if cmd == "start_camera":
            self._start_camera()
        elif cmd == "stop_camera":
            self._stop_camera()

    # ==================== 状态 + 广播 ====================

    @classmethod
    def _set_status(cls, status, message=""):
        cls._camera_status = status
        cls._status_message = message
        cls._broadcast({"type": "camera_status", "status": status, "message": message})

    @classmethod
    def _broadcast(cls, data: dict):
        """在主线程调用，直接写消息，无需 IOLoop 调度"""
        dead = []
        for c in list(cls.clients):
            try:
                c.write_message(data)
            except tornado.websocket.WebSocketClosedError:
                dead.append(c)
        for c in dead:
            cls.clients.discard(c)

    @classmethod
    def _on_gesture_event(cls, action, gesture):
        cls._broadcast({"type": "gesture_event", "action": action, "gesture": gesture})
        logger.info(f"[GESTURE] {action} — {gesture}")
        # 握拳关闭摄像头：事件在服务端直接执行
        if action == "EVENT_CLOSE_CAMERA":
            cls._stop_camera()

    @classmethod
    def _on_gesture_state(cls, action, gesture):
        cls._broadcast({"type": "gesture_state", "action": action, "gesture": gesture})
        # 当 runner 内部遇到错误时更新全局相机状态
        if action == CAMERA_ERROR:
            cls._set_status(CAMERA_ERROR, gesture)
        elif action == CAMERA_RUNNING and cls._camera_status != CAMERA_RUNNING:
            cls._set_status(CAMERA_RUNNING, gesture)

    # ==================== 摄像头控制 ====================

    @classmethod
    def _start_camera(cls):
        if cls._runner is not None:
            return
        cls._set_status(CAMERA_STARTING, "正在搜索摄像头...")

        # 1. 发现摄像头
        cap, err = _discover_camera()
        if cap is None:
            cls._set_status(CAMERA_ERROR, err)
            return

        # 2. 主线程加载 MediaPipe
        cls._set_status(CAMERA_STARTING, "正在加载手势识别模型...（首次约需 10-30 秒）")
        try:
            hands = create_hands()
            tracker = GestureTracker()
        except Exception as e:
            logger.error(f"模型加载失败: {e}")
            cls._set_status(CAMERA_ERROR, f"手势模型加载失败: {e}")
            cap.release()
            return

        # 3. 预热
        cls._set_status(CAMERA_STARTING, "正在预热手势模型...")
        warmup_ret, warmup_frame = cap.read()
        if warmup_ret and warmup_frame is not None:
            process_frame(warmup_frame, hands, tracker, draw_landmarks=False)

        # 4. 创建运行器 + 启动 PeriodicCallback (33ms ≈ 30fps)
        cls._runner = CameraRunner(cap, hands, tracker, cls._on_gesture_event, cls._on_gesture_state)
        cls._pc = PeriodicCallback(cls._runner.tick, 33)
        cls._pc.start()
        cls._set_status(CAMERA_RUNNING, "摄像头运行中 — 请做手势")
        logger.info("PeriodicCallback 已启动 (30fps)")

    @classmethod
    def _stop_camera(cls):
        if cls._pc:
            cls._pc.stop()
            cls._pc = None
        if cls._runner:
            cls._runner.release()
            cls._runner = None
        cls._set_status(CAMERA_STOPPED, "摄像头已关闭")
        logger.info("摄像头已停止")
