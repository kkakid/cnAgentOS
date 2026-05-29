# 手势控制 - 智能瞭望与智能问数系统
# pip install opencv-python mediapipe==0.10.13 pillow
import cv2
import mediapipe as mp
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def put_chinese_text(img, text, pos=(0, 0), color=(0, 255, 0), font_size=40):
    """使用 PIL 在 OpenCV 图像上叠加中文"""
    img_pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(img_pil)
    font = None
    for fp in [
        "C:/Windows/Fonts/simhei.ttf",
        "C:/Windows/Fonts/msyh.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    ]:
        try:
            font = ImageFont.truetype(fp, font_size)
            break
        except Exception:
            continue
    if font is None:
        font = ImageFont.load_default()
    draw.text(pos, text, font=font, fill=color)
    return cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)


# ==================== 手势判断函数 ====================

def is_fist(hand_landmarks):
    """握拳检测：四指指尖在对应 PIP 关节下方"""
    tips = [8, 12, 16, 20]
    pips = [6, 10, 14, 18]
    for tip, pip in zip(tips, pips):
        if hand_landmarks.landmark[tip].y < hand_landmarks.landmark[pip].y:
            return False
    return True


def is_ok_sign(hand_landmarks):
    """OK手势：拇指(4)食(8)捏圈 + 中(12)无(16)小(20)三指伸展"""
    if landmark_dist(hand_landmarks, 4, 8) >= 0.07:
        return False
    for tip, pip in [(12, 10), (16, 14), (20, 18)]:
        if hand_landmarks.landmark[tip].y >= hand_landmarks.landmark[pip].y:
            return False
    return True


def is_v_sign(hand_landmarks):
    """V字手势：食(8)中(12)伸展，无(16)小(20)拇(4)收起"""
    for tip, pip in [(8, 6), (12, 10)]:
        if hand_landmarks.landmark[tip].y >= hand_landmarks.landmark[pip].y:
            return False
    for tip, pip in [(16, 14), (20, 18)]:
        if hand_landmarks.landmark[tip].y < hand_landmarks.landmark[pip].y:
            return False
    if hand_landmarks.landmark[4].y < hand_landmarks.landmark[3].y:
        return False
    # 食中指之间需有间距（避免并拢误判）
    if landmark_dist(hand_landmarks, 8, 12) < 0.04:
        return False
    return True


def is_spread_palm(hand_landmarks):
    """五指张开：五指全伸展 + 相邻指尖间距足够大"""
    # 五指全伸展
    for tip, pip in [(8, 6), (12, 10), (16, 14), (20, 18)]:
        if hand_landmarks.landmark[tip].y >= hand_landmarks.landmark[pip].y:
            return False
    if hand_landmarks.landmark[4].y < hand_landmarks.landmark[3].y:
        return False
    # 相邻指尖间距 > 阈值（真正张开而非并拢）
    pairs = [(4, 8), (8, 12), (12, 16), (16, 20)]
    if any(landmark_dist(hand_landmarks, a, b) < 0.06 for a, b in pairs):
        return False
    return True


def landmark_dist(lm, i, j):
    """两个关键点之间的归一化欧氏距离"""
    a, b = lm.landmark[i], lm.landmark[j]
    return np.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2)


def get_palm_center(hand_landmarks):
    """手掌中心：腕(0) + 四指根部(5,9,13,17) 的 x/y 均值，比单点手腕更稳定"""
    indices = [0, 5, 9, 13, 17]
    cx = sum(hand_landmarks.landmark[i].x for i in indices) / len(indices)
    cy = sum(hand_landmarks.landmark[i].y for i in indices) / len(indices)
    return cx, cy


def is_pinch(hand_landmarks, threshold=0.06):
    """双指捏合：拇指尖(4)与食指尖(8)距离小于阈值"""
    return landmark_dist(hand_landmarks, 4, 8) < threshold


# ==================== 手势状态机 ====================

class GestureTracker:
    """跟踪手势状态，提供去重和冷却机制"""

    def __init__(self):
        self._swipe_x0 = None
        self._swipe_t = 0
        self._swipe_cd = 0

        self._pull_y0 = None
        self._pull_t = 0
        self._pull_cd = 0

        self._pinch_prev = False
        self._fist_cnt = 0
        self._fist_hold = 15
        self._ok_cnt = 0
        self._v_cnt = 0
        self._spread_cnt = 0
        self._pose_hold = 10       # 静态手势通用保持帧数 (~0.3s)

        self.cooldown = 60
        self.swipe_threshold = 0.15
        self.swipe_timeout = 30
        self.pull_threshold = 0.12
        self.pull_timeout = 30

    def tick(self):
        if self._swipe_cd > 0:
            self._swipe_cd -= 1
        if self._pull_cd > 0:
            self._pull_cd -= 1

    def reset_dynamic(self):
        self._swipe_x0 = None
        self._swipe_t = 0
        self._pull_y0 = None
        self._pull_t = 0
        self._fist_cnt = 0
        self._ok_cnt = 0
        self._v_cnt = 0
        self._spread_cnt = 0

    def detect_swipe(self, wrist_x):
        if self._swipe_cd > 0:
            return None
        if self._swipe_x0 is None:
            self._swipe_x0 = wrist_x
            self._swipe_t = 0
            return None
        self._swipe_t += 1
        if self._swipe_t > self.swipe_timeout:
            self._swipe_x0 = wrist_x
            self._swipe_t = 0
            return None
        dx = wrist_x - self._swipe_x0
        if abs(dx) > self.swipe_threshold:
            d = "swipe_right" if dx > 0 else "swipe_left"
            self._swipe_x0 = None
            self._swipe_cd = self.cooldown
            return d
        return None

    def detect_pull_down(self, wrist_y):
        if self._pull_cd > 0:
            return None
        if self._pull_y0 is None:
            self._pull_y0 = wrist_y
            self._pull_t = 0
            return None
        self._pull_t += 1
        if self._pull_t > self.pull_timeout:
            self._pull_y0 = wrist_y
            self._pull_t = 0
            return None
        dy = wrist_y - self._pull_y0
        if dy > self.pull_threshold:
            self._pull_y0 = None
            self._pull_cd = self.cooldown
            return "pull_down"
        return None

    def _hold_detect(self, is_active, counter_name):
        """通用保持检测：姿态保持 N 帧后触发一次"""
        cnt = getattr(self, counter_name)
        if is_active:
            cnt += 1
            setattr(self, counter_name, cnt)
            if cnt >= self._pose_hold:
                setattr(self, counter_name, 0)
                return True
        else:
            setattr(self, counter_name, 0)
        return False

    def detect_pinch(self, pinching):
        if pinching and not self._pinch_prev:
            self._pinch_prev = True
            return "pinch"
        if not pinching:
            self._pinch_prev = False
        return None

    def detect_fist_hold(self, is_fist_state):
        """握拳保持 N 帧后触发关闭摄像头事件"""
        if is_fist_state:
            self._fist_cnt += 1
            if self._fist_cnt >= self._fist_hold:
                self._fist_cnt = 0
                return "fist_hold"
        else:
            self._fist_cnt = 0
        return None


# ==================== 工厂函数 ====================

def create_hands():
    return mp.solutions.hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        min_detection_confidence=0.7,
        min_tracking_confidence=0.7,
    )


def process_frame(frame, hands, tracker, draw_landmarks=True):
    """处理单帧，返回 (frame, text, action, is_event)"""
    frame = cv2.flip(frame, 1)
    h, w, _ = frame.shape
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = hands.process(rgb)

    text = "未检测到手"
    action = ""
    is_event = False

    if result.multi_hand_landmarks:
        lm = result.multi_hand_landmarks[0]

        if draw_landmarks:
            mp.solutions.drawing_utils.draw_landmarks(
                frame, lm, mp.solutions.hands.HAND_CONNECTIONS,
                mp.solutions.drawing_utils.DrawingSpec(color=(0, 255, 0), thickness=2, circle_radius=2),
                mp.solutions.drawing_utils.DrawingSpec(color=(255, 255, 255), thickness=1),
            )

        palm_x, palm_y = get_palm_center(lm)
        tracker.tick()

        pinching = is_pinch(lm)
        fist_now = is_fist(lm)
        ok_now = is_ok_sign(lm)
        v_now = is_v_sign(lm)
        spread_now = is_spread_palm(lm)
        detected = False

        # 左右滑动手势 → 切换功能模块
        swipe = tracker.detect_swipe(palm_x)
        if swipe:
            text, action, detected = ("左滑", "EVENT_SWIPE_LEFT", True) if swipe == "swipe_left" else ("右滑", "EVENT_SWIPE_RIGHT", True)

        # 下拉手势 → 刷新数据
        if not detected:
            pull = tracker.detect_pull_down(palm_y)
            if pull:
                text, action, detected = "下拉刷新", "EVENT_PULL_REFRESH", True

        # 双指捏合 → 返回上一级
        if not detected:
            r = tracker.detect_pinch(pinching)
            if r:
                text, action, detected = "双指捏合", "EVENT_GO_BACK", True

        # OK手势(三指伸展) → 全局搜索
        if not detected and tracker._hold_detect(ok_now, "_ok_cnt"):
            text, action, detected = "三指搜索", "EVENT_GLOBAL_SEARCH", True

        # V字手势 → 语音输入
        if not detected and tracker._hold_detect(v_now, "_v_cnt"):
            text, action, detected = "画圈语音", "EVENT_VOICE_INPUT", True

        # 五指张开 → 控制台
        if not detected and tracker._hold_detect(spread_now, "_spread_cnt"):
            text, action, detected = "五指张开", "EVENT_DASHBOARD", True

        # 握拳0.5s → 关闭摄像头
        if not detected and tracker.detect_fist_hold(fist_now):
            text, action, detected = "握拳关闭", "EVENT_CLOSE_CAMERA", True

        if not detected:
            if fist_now:
                text, action = "握拳", "STATE_FIST"
            else:
                text, action = "张开", "STATE_OPEN"

        is_event = detected

        cv2.putText(frame, f"Gesture: {text}", (10, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        if action:
            cv2.putText(frame, f"Action: {action}", (10, 75),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 1)

        if pinching:
            t4, t8 = lm.landmark[4], lm.landmark[8]
            cx, cy = int((t4.x + t8.x) / 2 * w), int((t4.y + t8.y) / 2 * h)
            cv2.circle(frame, (cx, cy), 12, (0, 0, 255), 2)
    else:
        tracker.reset_dynamic()

    cv2.putText(frame, "Q:退出 | 手势操作已就绪", (10, h - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (128, 128, 128), 1)
    return frame, text, action, is_event


# ==================== 独立调试入口 ====================
if __name__ == "__main__":
    hands = create_hands()
    tracker = GestureTracker()
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)

    print("=" * 55)
    print("  手势控制模块 — 独立调试")
    print("  左/右滑=切换模块 | 捏合=返回 | 下拉=刷新 | 三指=搜索")
    print("  按 Q 退出")
    print("=" * 55)

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        frame, text, action, is_event = process_frame(frame, hands, tracker)
        if is_event:
            print(f"[GESTURE] {action} — {text}")
        cv2.imshow("Gesture Control", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    print("手势控制模块已退出。")
