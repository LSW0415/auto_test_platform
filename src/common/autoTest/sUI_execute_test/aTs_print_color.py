import sys
import time
from colorama import init, Fore, Back, Style

# 初始化colorama，自动处理Windows兼容性


class PrintTestColor(object):

    def __init__(self):
        init(autoreset=True)
    # 修改print输出内容的颜色
    def modify_print_color(self, text,alert_level="NORMAL"):

        # 颜色映射
        color_map = {
            "NORMAL": Style.RESET_ALL,
            "ALAM": Fore.RED + Style.BRIGHT,
            "PASS": Fore.GREEN,
            "WARNING": Fore.YELLOW,
            "ERROR": Fore.RED + Style.BRIGHT,
            "FAIL": Fore.RED + Style.BRIGHT,
            "INFO": Fore.BLUE,
            "DEBUG": Fore.MAGENTA,
            "SUCCESS": Fore.GREEN + Style.BRIGHT,
        }
        color = color_map.get(alert_level)
        print(f"{color}{text}")