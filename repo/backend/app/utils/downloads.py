from starlette.responses import FileResponse


class TemporaryExportResponse(FileResponse):
    """流式发送已完整写入的导出文件，发送完成或中断后释放工作目录。"""
    def __init__(self, path, workspace, *, media_type, headers):
        super().__init__(path, media_type=media_type, headers=headers, stat_result=path.stat())
        self.workspace = workspace

    async def __call__(self, scope, receive, send):
        try:
            await super().__call__(scope, receive, send)
        finally:
            self.workspace.cleanup()
