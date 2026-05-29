import hashlib
import logging
import os
import tornado.web
from app.controllers.base import BaseHandler
from app.models.db import get_connection

logger = logging.getLogger(__name__)

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "static", "uploads")


class ImFileApiHandler(BaseHandler):
    """IM文件接口"""

    def _get_user_id(self, username):
        with get_connection() as conn:
            row = conn.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
            return row["id"] if row else 0

    @tornado.web.authenticated
    def post(self):
        """上传文件"""
        try:
            username = self.current_user.decode("utf-8") if isinstance(self.current_user, bytes) else self.current_user
            user_id = self._get_user_id(username)

            # 读取上传的文件
            file_info = self.request.files.get("file", None)
            if not file_info:
                self.write({"code": 1, "msg": "未找到上传文件"})
                return

            uploaded_file = file_info[0]
            original_name = uploaded_file["filename"]
            body = uploaded_file["body"]

            # 计算 MD5
            md5_hash = hashlib.md5(body).hexdigest()

            # 确保上传目录存在
            os.makedirs(UPLOAD_DIR, exist_ok=True)

            # 保存文件，用 MD5 去重
            ext = os.path.splitext(original_name)[1] if "." in original_name else ""
            stored_name = f"{md5_hash}{ext}"
            stored_path = os.path.join(UPLOAD_DIR, stored_name)
            relative_path = f"/static/uploads/{stored_name}"

            if not os.path.exists(stored_path):
                with open(stored_path, "wb") as f:
                    f.write(body)

            file_size = len(body)

            # 根据扩展名推断 MIME 类型
            mime_map = {
                ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
                ".gif": "image/gif", ".bmp": "image/bmp", ".webp": "image/webp",
                ".pdf": "application/pdf", ".doc": "application/msword",
                ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                ".xls": "application/vnd.ms-excel",
                ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                ".ppt": "application/vnd.ms-powerpoint",
                ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
                ".txt": "text/plain", ".md": "text/markdown",
                ".zip": "application/zip", ".rar": "application/x-rar-compressed",
                ".mp3": "audio/mpeg", ".mp4": "video/mp4",
                ".wav": "audio/wav", ".ogg": "audio/ogg",
            }
            mime_type = mime_map.get(ext.lower(), "application/octet-stream")

            with get_connection() as conn:
                # 检查是否有相同 MD5 的文件记录（去重）
                existing = conn.execute(
                    "SELECT * FROM im_files WHERE md5_hash=?",
                    (md5_hash,)
                ).fetchone()
                if existing:
                    # 增加引用计数
                    conn.execute(
                        "UPDATE im_files SET ref_count = ref_count + 1 WHERE id=?",
                        (existing["id"],)
                    )
                    file_id = existing["id"]
                else:
                    conn.execute(
                        """INSERT INTO im_files (original_name, stored_path, file_size, mime_type, md5_hash, uploaded_by)
                           VALUES (?, ?, ?, ?, ?, ?)""",
                        (original_name, relative_path, file_size, mime_type, md5_hash, user_id)
                    )
                    file_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]

                file_record = conn.execute("SELECT * FROM im_files WHERE id=?", (file_id,)).fetchone()
                self.write({"code": 0, "data": dict(file_record), "msg": "上传成功"})
        except Exception as e:
            logger.error(f"Upload file error: {e}")
            self.write({"code": 1, "msg": f"文件上传失败: {str(e)}"})

    @tornado.web.authenticated
    def get(self):
        """下载文件"""
        try:
            file_id = int(self.get_argument("file_id"))
            with get_connection() as conn:
                file_record = conn.execute(
                    "SELECT * FROM im_files WHERE id=?",
                    (file_id,)
                ).fetchone()
                if not file_record:
                    self.set_status(404)
                    self.write({"code": 1, "msg": "文件不存在"})
                    return

                file_path = file_record["stored_path"]
                absolute_path = os.path.join(
                    os.path.dirname(__file__), "..", file_path.lstrip("/")
                )
                absolute_path = os.path.abspath(absolute_path)

                if not os.path.exists(absolute_path):
                    self.set_status(404)
                    self.write({"code": 1, "msg": "文件已被删除或不存在"})
                    return

                original_name = file_record["original_name"]
                mime_type = file_record.get("mime_type", "application/octet-stream")

                self.set_header("Content-Type", mime_type)
                self.set_header(
                    "Content-Disposition",
                    f'attachment; filename="{original_name}"'
                )

                with open(absolute_path, "rb") as f:
                    self.write(f.read())
        except Exception as e:
            logger.error(f"Download file error: {e}")
            self.set_status(500)
            self.write({"code": 1, "msg": f"文件下载失败: {str(e)}"})
