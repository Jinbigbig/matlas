"""兼容入口：旧任务仍按此文件名调用，实际执行 import_data。

站内导入逻辑在 import_data.py；本文件只是一层转发，便于旧的外部任务平滑过渡。
"""
from import_data import main

if __name__ == "__main__":
    main()
