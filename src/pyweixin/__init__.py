'''
pyweixin
========

pywechat下的微信4.1+版本的自动化工具
    可前往 'https://github.com/Hello-Mr-Crab/pywechat' 查看详情


Modules
-------
    - `WeChatTools`:  该模块中封装了Tools与Navigator两个静态类,主要用来辅助WeChatAuto实现其他自动化功能(仅 Windows)
    - `WeChatAuto`:  pyweixin的主要模块,其内部包含消息,通讯录,文件,好友设置,朋友圈,自动回复,消息监控,微信设置这几个功能对应的静态类(仅 Windows)
    - `WinSettings`:  一些修改windows系统设置的方法(仅 Windows)
    - `Uielements`:  微信主界面内各种UI元素的POM封装(kwargs格式,适用于pywinauto的window,child_window,descendants,children四种定位元素方法)
    - `utils.py`:  内置一些配合WeChatAuto实现自动化的函数,比如@好友,遍历会话列表扫描新消息等(仅 Windows)
    - `Warnings`:  一些可能触发的警告
    - `platform`:  平台抽象层。`platform.backend()` 返回当前平台的驱动;
                   Linux 后端见 `platform.linux` 与 `linux_auto`(AT-SPI + XTest)
    - `linux_auto`: Linux 下的最小可用 API(打开会话、发消息、读消息)

Examples
--------

    >>> from pyweixin.WeChatAuto import Monitor
    >>> from pyweixin.WeChatTools import Navigator
    >>> dialog_window=Navigator.open_seperate_dialog_window(friend='好友')
    >>> newMessages=Monitor.listen_on_chat(dialog_window,'1min')

支持版本:
--------
    - `Python版本`: 3.10+(需支持TypeHint)
    - `微信版本`:  4.1.6+

注意:
-----
    使用pyweixin时要保证微信已经登录!
    Linux侧需要微信带QT_LINUX_ACCESSIBILITY_ALWAYS_ON=1启动,详见docs/LINUX.md


Have fun in WechatAutomation (＾＿－)
====
'''

from pyweixin.WeChatAuto import (AutoReply, Collections, Call, Contacts, Files, FriendSettings, Messages, Moments, Monitor, Settings)
from pyweixin.WeChatTools import Tools, Navigator
from pyweixin.WinSettings import SystemSettings
from pyweixin.Config import GlobalConfig


#Author:Hello-Mr-Crab
#Contributor:Viper,Chanpoe,mrhan1993,nmhjklnm,clen1,guanjt3,Yjppj,SamCheng0717
#Linux backend:AT-SPI2 + XTest(见 platform/linux)
