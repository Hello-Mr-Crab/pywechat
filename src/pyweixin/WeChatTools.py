'''
 
WeChatTools
===========
该模块中封装了Tools与Navigator两个静态类,主要用来辅助WeChatAuto实现其他自动化功能。


Tools
------

    - `is_weixin_running`: 判断微信是否在运行
    - `where_weixin`: 查找微信路径
    - `get_current_wxid`: 获取当前登录账号wxid
    - `where_wxid_folder`: 当前登录微信的wxid文件夹
    - `where_msg_folder`: 获取微信msg文件夹路径
    - `where_chatfiles_folder`: 获取微信聊天文件存放路径(文件夹)
    - `where_userlib_folder`: 获取微信userlib文件夹路径(可用来获取版本号)
    - `cancle_pin`: 取消窗口置顶,为了保证准确性(基于微信主界面的操作,必须让微信主界面置于顶层,不然在当前界面内乱点就尴尬了),
        open_weixin需要将微信主窗口置于桌面顶层,但这可能导致打开微信内独立(比如朋友圈)窗口时,该窗口无法自动浮于微信窗口顶层,
        只是在微信主界面底部,为解决该问题,已在涉及各种类似操作的方法中调用过该方法,如果二次开发时遇到这个特性,可以使用该方法取消微信主窗口置顶
    - `move_window_to_center`: 将未全屏的窗口移动到屏幕中央
    - `...`
    - `is_scrollable`: 判断列表类型UI是否可以滚动

Navigator
----------

    - `open_weixin`: 打开微信主界面
    - `find_friend_in_SessionList`: 在会话列表中查找好友
    - `open_moments`: 打开通讯录界面
    - `open_moments`: 打开通讯录管理界面
    - `open_moments`: 打开收藏
    - `open_moments`: 打开朋友圈
    - `open_channels`: 打开视频号
    - `open_search`: 打开搜一搜
    - `open_miniprograme_pane`: 打开小程序面板
    - `open_settings`: 打开设置
    - `open_chatfiles`: 打开微信聊天文件
    - `open_dialog_window`: 打开与好友的聊天窗口
    - `open_friend_profile`:打开好友个人简介界面
    - `open_chatinfo`:  打开好友或群聊右侧的聊天信息界面
    - `open_friend_profile`: 打开好友的个人简介界面
    - `open_friend_moments`: 打开好友的朋友圈窗口
    - `open_chat_history`: 打开与好友聊天记录窗口
    - `search_miniprogram`: 搜索并打开指定小程序
    - `search_official_account`: 搜索并打开指定公众号
    - `search_channels`: 打开视频号并搜索指定内容


Examples
========
使用该模块的方法时,你可以:
    ```
    >>> from pyweixin.WeChatTools import Navigator
    >>> Navigator.open_dialog_window(name='一家人')
    ```
或者:
    ```
    >>> from pyweixin import Navigator
    >>> Navigator.open_dialog_window(friend='一家人')
    ```

Also:
=====

    pyweixin内所有方法的位置参数的支持全局设置,be like:

    ```
    from pyweixin import Navigator,GlobalConfig
    GlobalConfig.load_delay=3
    GlobalConfig.is_maximize=True
    GlobalConfig.close_weixin=False
    Navigator.search_channels(search_content='微信4.0')
    Navigator.search_miniprogram(name='问卷星')
    Navigator.search_official_account(name='微信')
    ```
                                                                    
'''

# ██████  ██    ██ ██     ██ ███████  ██████ ██   ██  █████  ████████ 
# ██   ██  ██  ██  ██     ██ ██      ██      ██   ██ ██   ██    ██    
# ██████    ████   ██  █  ██ █████   ██      ███████ ███████    ██    
# ██         ██    ██ ███ ██ ██      ██      ██   ██ ██   ██    ██    
# ██         ██     ███ ███  ███████  ██████ ██   ██ ██   ██    ██    
                                                                    
                                                                    
                                                                    
############################外部依赖###########################
import os
import re
import time
import winreg
import psutil
import win32api
import pyautogui
import win32gui
import win32con
from PIL import Image
from typing import Literal
from packaging import version
from pywinauto import mouse,Desktop
from pywinauto.controls.uia_controls import ListViewWrapper,ListItemWrapper,EditWrapper #TypeHint要用到
from pywinauto import WindowSpecification
#################内部依赖############################################
from .Config import GlobalConfig
#所有可能出现的异常
from .Errors import NetWorkError
from .Errors import NoSuchFriendError
from .Errors import NotFriendError,NotStartError,NotLoginError
from .Errors import NoResultsError,NotInstalledError,NotFoundError
from .Uielements import MousePos#点击位置
from pyweixin.Uielements import (Main_window,SideBar,Independent_window,ListItems,Special_Labels,Regex_Patterns,
Buttons,Texts,TabItems,Lists,Edits,Windows,Panes,MenuItems,Login_window)#导入的是自动判断语言后的实例化对象,如果自行使用需要导入xxx_Control
from pyweixin.WinSettings import SystemSettings 
##########################################################################################
desktop=Desktop(backend='uia')#Window桌面
pyautogui.FAILSAFE=False#防止鼠标在屏幕边缘处造成的误触
class Tools():
    '''
    一些关于PC微信的工具,主要是获取路径和ui状态相关的一些方法
    ''' 
    @staticmethod
    def about_weixin()->dict:
        '''获取关于微信的一些基本信息'''
        exe_path=Tools.where_weixin()
        userlib_folder=Tools.where_userlib_folder()
        wxid_folder=Tools.where_wxid_folder()
        wxid=Tools.get_current_wxid()
        nickname=Tools.get_nickname()
        version=GlobalConfig.Version
        language=GlobalConfig.language
        chatfiles_folder=Tools.where_chatfiles_folder()
        return {'exe路径':exe_path,'版本':version,'语言':language,'昵称':nickname,'wxid':wxid,'wxid目录':wxid_folder,'微信配置目录':userlib_folder,'聊天文件目录':chatfiles_folder}
    
    @staticmethod
    def get_nickname(is_maximize:bool=None)->str:
        if is_maximize is None:is_maximize=GlobalConfig.is_maximize
        nickname=''
        main_window=Navigator.open_weixin(is_maximize=is_maximize)
        ContactHeadButon=Buttons.ContactHeadButon
        ContactHeadButon['found_index']=0
        nickname_button=main_window.child_window(**ContactHeadButon)
        if nickname_button.exists(timeout=0.3):
            nickname=nickname_button.window_text()
            main_window.close()
        return nickname

    @staticmethod
    def is_weixin_running()->bool:
        '''
        该方法通过检测当前windows系统的进程中
        是否有Weixin.exe该项进程来判断微信是否在运行
        '''
        for process in psutil.process_iter(['name']):
            if process.info['name'].lower()=='weixin.exe':
                return True
        return False
    
    @staticmethod
    def where_weixin(copy_to_clipboard:bool=False)->str:
        '''该方法用来查找微信的路径
        Args:
            copy_to_clipboard:是否将微信路径复制到剪贴板
        Returns:
            weixin_path:微信exe路径
        ''' 
        try:
            reg_path=r"Software\Tencent\Weixin"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,reg_path) as key:
                Installdir=winreg.QueryValueEx(key,"InstallPath")[0]
            weixin_path=os.path.join(Installdir,'Weixin.exe')
            if copy_to_clipboard:
                SystemSettings.copy_text_to_clipboard(weixin_path)
                print("已将微信路径复制到剪贴板")
            return weixin_path
        except FileNotFoundError:
            raise NotInstalledError
    
    @staticmethod
    def where_wxid_folder(open_folder:bool=False)->str:
        '''
        该方法用来获取当前登录微信的wxid文件夹
        使用时微信必须登录,否则无法获取到完整路径
        注意,若定位到错误的wxid需要关闭微信重启软件(内存数据有缓存)
        Args:
            open_folder:是否打开存放聊天文件的文件夹,默认不打开
        Returns:
            wxid_folder:wxid文件夹路径
        '''
        possible_process=[]
        weixin_process=None
        for process in psutil.process_iter(['pid', 'name','cmdline']):
            if process.info['name']=='Weixin.exe':
                possible_process.append(process)
        weixin_process=next((proc for proc in possible_process if not any('--type' in arg for arg in proc.info['cmdline'] or [])),None)
        if not weixin_process:
            return ''
        #只要微信登录了,就一定会用到本地聊天文件保存位置:xwechat_files下的wxid文件夹db_storage内的MMKV文件,这是微信用来快速读写本地的sqlite数据库
        #只需要获取到这个文件路径后,获取前两级目录即可得到wxid文件夹,这个文件夹里包含了聊天纪录数据,联系人等库,聊天文件等一系列内容
        wxid_folder=''
        for mem_map in weixin_process.memory_maps():
            if 'MMKV'  in mem_map.path:
                wxid_folder=os.path.dirname(mem_map.path).replace('db_storage','').replace('MMKV','')
                break
        if wxid_folder:wxid_folder=os.path.normpath(wxid_folder)
        if open_folder:os.startfile(wxid_folder)
        return wxid_folder

    @staticmethod
    def where_msg_folder(open_folder:bool=False)->str:
        '''
        该方法用来获取微信msg文件夹路径
        使用时微信必须登录,否则无法获取到完整路径
        Args:
            open_folder:是否打开存放聊天文件的文件夹,默认不打开
        Returns:
            msg_folder:msg文件夹路径
        '''
        msg_folder=''
        wxid_folder=Tools.where_wxid_folder(open_folder=False)
        if wxid_folder:msg_folder=os.path.join(wxid_folder,'msg')
        if open_folder:os.startfile(msg_folder)
        return msg_folder

    @staticmethod
    def where_favoriteTemp_folder(open_folder:bool=False)->str:
        '''
        该方法用来获取微信收藏的缓存文件夹路径(收藏界面内预览过的所有东西都会存在这里)
        Args:
            open_folder:是否打开该文件夹,默认不打开
        Returns:
            msg_folder:msg文件夹路径
        '''
        favoriteTemp_folder=''
        wxid_folder=Tools.where_wxid_folder(open_folder=False)
        if wxid_folder:favoriteTemp_folder=os.path.join(wxid_folder,'business','favorite','temp')
        if open_folder:os.startfile(favoriteTemp_folder)
        return favoriteTemp_folder

    @staticmethod
    def where_db_folder(open_folder:bool=False)->str:
        '''
        该方法用来获取微信db_storage文件夹路径
        使用时微信必须登录,否则无法获取到完整路径
        Args:
            open_folder:是否打开存放db文件的文件夹,默认不打开
        Returns:
            db_folder:db_storage文件夹路径
        '''
        db_storage=''
        wxid_folder=Tools.where_wxid_folder(open_folder=False)
        if wxid_folder:db_storage=os.path.join(wxid_folder,'db_storage')
        if open_folder:os.startfile(db_storage)
        return db_storage

    @staticmethod
    def where_chatfiles_folder(open_folder:bool=False)->str:
        '''
        该方法用来获取微信聊天文件存放路径(文件夹)
        使用时微信必须登录,否则无法获取到路径
        Args:
            open_folder:是否打开存放聊天文件的文件夹,默认不打开
        Returns:
            chatfile_folder:聊天文件存放路径
        '''
        chatfile_folder=''
        wxid_folder=Tools.where_wxid_folder(open_folder=False)
        if wxid_folder:
            chatfile_folder=os.path.join(wxid_folder,'msg','file')
        if open_folder:os.startfile(chatfile_folder)
        return chatfile_folder
    
    @staticmethod
    def where_video_folder(open_folder:bool=False)->str:
        '''
        该方法用来获取微信Video文件夹路径
        使用时微信必须登录,否则无法获取到完整路径
        Args:
            open_folder:是否打开存放聊天文件的文件夹,默认不打开
        Returns:
            video_folder:video文件夹路径
        '''
        video_folder=''
        msg_folder=Tools.where_msg_folder(open_folder=False)
        if msg_folder:video_folder=os.path.join(msg_folder,'video')
        if open_folder:os.startfile(video_folder)
        return video_folder

    @staticmethod
    def where_userlib_folder(open_folder:bool=False)->str:
        '''
        通过weixin.exe的命令行参数获取微信userlib路径
        Returns:
            userlib_folder:微信userlib文件夹根目录是微信版本号
        '''
        cmdline=''
        userlib_folder=''
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            if proc.info['name'] and 'weixin' in proc.info['name'].lower():
                cmdline=proc.info['cmdline']
                if '--user-lib-dir' in cmdline:break
        user_lib_dir=re.search(r'--user-lib-dir=(.*)',cmdline[1])
        if user_lib_dir is not None:userlib_folder=os.path.normpath(user_lib_dir.group(1))
        if open_folder:os.startfile(userlib_folder)
        return userlib_folder

    @staticmethod
    def get_current_wxid()->str:
        '''该方法用来获取当前登录账号的wxid,只有登录后才可以获取到
        登录过多个账号可能有缓存,需要重启微信(关闭再打开)
        Returns:
            wxid:当期登录微信号的wxid
        '''
        wxid_folder=Tools.where_wxid_folder(open_folder=False)
        wxid_pattern=re.compile(r'wxid_\w+\d+')
        wxid=wxid_pattern.search(wxid_folder)
        if wxid:return wxid.group(0)
        return ''
        
    @staticmethod
    def get_weixin_version():
        '''通过查询注册表来获取微信版本
        Returns:
            weixin_version:微信版本号,4.1.x.xx
        '''
        try:
            reg_path=r"Software\Tencent\Weixin"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,reg_path) as key:
                int_version=winreg.QueryValueEx(key,"Version")[0]
                #0xf254186b,0xf25之后是微信版本,每隔一位加个.,最后两位16转10进制就是版本号
                hex_str=hex(int_version)[5:]
                weixin_version=f'{hex_str[0]}.{hex_str[1]}.{int(hex_str[2],16)}.{int(hex_str[-2:],16)}'
            return weixin_version
        except Exception:
            raise NotInstalledError

    @staticmethod
    def get_weixin_hwnd()->int:
        '''获取微信微信窗口句柄,如有多个默认返回首个
        Returns:
            hwnd:微信窗口句柄,UI树不可见为0
        '''
        weixin_classNames={'mmui::MainWindow','mmui::LoginWindow'}#mmui::MainWindow或mmui::LoginWindow
        def callback(hwnd, _):
            class_name=win32gui.GetClassName(hwnd)
            if class_name=="Qt51514QWindowIcon":#win32gui拿到的是Qt通用窗口
                hwnds.append(hwnd) 
        hwnds=[]
        win32gui.EnumWindows(callback,None)
        hwnds=[hwnd for hwnd in hwnds if desktop.window(handle=hwnd).class_name() in weixin_classNames]
        if not hwnds:return 0
        if hwnds:return hwnds[0]
    
    @staticmethod
    def language_detector()->(str|None):
        '''
        通过WechatAppex的命令行参数判断语言版本
        Returns:
            lang:简体中文,繁體中文,English
        '''
        lang=None
        cmdline=''
        cmdlines=[]
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            if proc.info['name'] and 'wechatappex' in proc.info['name'].lower():
                cmdlines.append(proc.info['cmdline'])#wechatappex.exr不止一个！所以把所有的exe命令行参数都保留
        for cmdline in cmdlines:
            cmd_str=' '.join(cmdline).lower()
            if '--type=renderer' in cmd_str:
                if '--lang=zh-cn' in cmd_str:lang='简体中文'
                if '--lang=zh-tw' in cmd_str:lang='繁體中文'
                if '--lang=en' in cmd_str:lang='English'
        return lang

    @staticmethod
    def cancel_pin(main_window:WindowSpecification):
        '''
        某些打开独立窗口的函数中需要调用一次该函数
        因为open_weixin方法默认将主窗口至于顶层
        '''
        win32gui.SetWindowPos(main_window.handle,win32con.HWND_NOTOPMOST,
        0, 0, 0, 0,win32con.SWP_NOMOVE|win32con.SWP_NOSIZE)

    @staticmethod
    def move_window_to_center(Window:dict=Main_window.MainWindow,Window_handle:int=0)->(WindowSpecification|None):
        '''该方法用来将已打开的界面移动到屏幕中央并返回该窗口的windowspecification实例
        Args:
            Window:pywinauto定位元素kwargs参数字典
            Window_handle:窗口句柄
        Returns:
            window:pywinauto窗口实例对象(WindowSpecification)
        '''
        if Window_handle==0:
            window=desktop.window(**Window)
        else:
            window=desktop.window(handle=Window_handle)
        if window.exists(timeout=0.2):
            handle=window.handle
            screen_width,screen_height=win32api.GetSystemMetrics(win32con.SM_CXSCREEN),win32api.GetSystemMetrics(win32con.SM_CYSCREEN)
            try:
                window.wait(wait_for='ready',timeout=2)
                window_width,window_height=window.rectangle().width(),window.rectangle().height()
                new_left=(screen_width-window_width)//2
                new_top=(screen_height-window_height)//2
                if screen_width!=window_width:
                    win32gui.MoveWindow(handle, new_left, new_top, window_width, window_height, True)
                    win32gui.SetWindowPos(handle,win32con.HWND_TOPMOST, 
                    0, 0, 0, 0,win32con.SWP_NOMOVE|win32con.SWP_NOSIZE)
            except ExceptionGroup:
                print(f'无法移动窗口至中央!')
        else:
            window=None
        return window

    @staticmethod
    def is_scrollable(list_control:ListViewWrapper,back:Literal['top','end']='top')->bool:
        '''
        该方法通过列表滚动首元素的变化情况来判断其是否可以竖直方向滚动
        Args:
            list_control:List类型控件
            back:回到列表的顶部还是底部,默认顶部
        Returns:
            scrollable:是否可以竖直方向滚动
        '''
        #List内一个元素也没有必然无法滚动
        if len(list_control.children())==0:return False
        list_control.set_focus()
        list_control.type_keys("{HOME}")
        first_children=list_control.children()[0]
        list_control.type_keys("{PGDN}")
        scrollable=list_control.children()[0]!=first_children
        if back=='top':list_control.type_keys("{HOME}") 
        if back=='end':list_control.type_keys("{END}")
        return scrollable

    @staticmethod
    def is_my_bubble(bubble:ListItemWrapper, left_width=65, threshold=120) -> bool:
        '''
        判断是否是自己发送的消息（通过检测左侧是否存在头像区域）
        Args:
            bubble: 聊天界面消息列表内的最后一条消息(ListItem)
            left_width:左侧检测区域宽度，微信头像一般在最左50~80px
            threshold:非背景像素的最小数量
        Returns:
            is_my_bubble: 该条消息是否为自己发送
        '''
        BG_DARK=(0x1E,0x1E,0x1F)#微信深色背景
        BG_LIGHT=(0xFA,0xFA,0xFA)#微信浅色背景

        def color_dist(c1,c2):
            return sum((a-b) ** 2 for a, b in zip(c1, c2)) ** 0.5
        
        rec=bubble.rectangle()
        img=bubble.capture_as_image()
        w,h=img.size
        if rec.top<0:
            #特别长的文本消息的top才小于0，只有一部分在聊天区域，此时使用背景像素有没有绿色来判断而不是直接去看左侧有没有头像(有没有)
            bottom_height=min(120,h)
            third_w=w//3
            #右侧区域（自己气泡应该在的位置）
            right_part=img.crop((2 * third_w, h - bottom_height, w, h))
            green_count = 0
            for r, g, b in right_part.getdata():
                # 微信绿色气泡特征
                if g > 140 and g > r + 30 and g > b + 30:
                    green_count += 1
                    if green_count >= threshold:
                        return True
            return False

        else:#正常消息都在可见区域内
            #取最左侧区域（头像区域）
            x_end=min(left_width, w)
            region=img.crop((0, 0, x_end, h))
            pixels=list(region.getdata())
            non_bg_count=0
            for r, g, b in pixels:
                d1=color_dist((r, g, b), BG_DARK)
                d2=color_dist((r, g, b), BG_LIGHT)
                #既不像深色背景，也不像浅色背景 → 认为是内容（头像）
                if d1>threshold and d2>threshold:
                    non_bg_count+=1
                    #提前结束，提高性能
                    if non_bg_count>=threshold*2:
                        break
            #左侧有头像→对方发的（返回False）
            #左侧无头像→自己发的（返回True）
            has_avatar_on_left=non_bg_count>=threshold
            return not has_avatar_on_left
        
    @staticmethod
    def is_group_chat(main_window:WindowSpecification)->bool:
        '''判断当前聊天界面是否是群聊
        Args:
            main_window:微信主界面
        '''
        return main_window.child_window(**Texts.GroupLabelText).exists(timeout=0.1)

    @staticmethod
    def is_sns_at_bottom(listview:ListViewWrapper,listitem:ListItemWrapper)->bool:
        '''判断一个好友的朋友圈详情页面是否到达底部
        Args:
            listview:好友朋友圈详情列表,即Uielements内的Lists.SnsDetailList
            listitem:在列表中要判断是否为底部的listitem
        '''
        next_item=Tools.get_next_item(listview,listitem)
        if next_item.class_name()=='mmui::AlbumBaseCell' and next_item.window_text()=='':#到达最底部
            return True
        return False

    @staticmethod
    def activate_chatList(chatList:ListViewWrapper):
        '''主界面或聊天窗口右侧的消息列表滑块激活并至于底部
        Args:
            chatList:主界面或聊天窗口右侧的消息列表,即Uielements内的Lists.FriendChatList
        '''
        ActivatePos=MousePos(chatList).ActiveChatListPos
        mouse.click(coords=ActivatePos)
        chatList.type_keys('{END}')          
    
    @staticmethod
    def activate_chatHistoryList(chat_history_list:ListViewWrapper):
        '''点击激活聊天记录列表,这样后续可以按键选中
        Args:
            chat_history_list:聊天记录列表,即Uielements内的Lists.ChatHistoryList
        '''
        ActivatePos=MousePos(chat_history_list).ActiveChatHistoryListPos
        mouse.move(coords=ActivatePos)
        chat_history_list.type_keys('{HOME}'*2)

    @staticmethod
    def activate_momentsList(moments_list:ListViewWrapper):
        '''点击一下激活好友朋友圈列表
        Args:
            moments_list:好友朋友圈列表,即Uielements内的Lists.MomentsList
        '''
        # 好友朋友圈列表第0个item是封面,第1个item是微信留着给个签的
        # 无论有无个签这个listiem都是空着无内容,所以点击这个来让焦点focus到主界面右侧的朋友圈
        signature_item=moments_list.children()[1]
        signature_item.click_input()
    
    # @staticmethod
    # def activate_favdetailList(favdetailList:ListViewWrapper):
    #     '''收藏主界面右侧的收藏列表激活并至于底部
    #     Args:
    #         favdetailList:主界面右侧的收藏列表
    #     '''
    #     ActivatePos=MousePos(favdetailList).ActiveChatListPos
    #     mouse.click(coords=ActivatePos)
    #     avdetailList.type_keys('{Home}') 
    
    @staticmethod
    def get_next_item(listview:ListViewWrapper,listitem:ListItemWrapper)->(ListItemWrapper|None):
        '''获取当前listview中给定的listitem的下一个,如果该listitem是最后一个或不在该listview则返回None
        Args:
            listview:pywinauto中control_type为List的ListViewWrapper
            listitem:在该listview中的子元素
        '''
        items=listview.children()
        for i in range(len(items)):
            if items[i]==listitem and i<len(items)-1:
                return items[i+1]
        return None

    @staticmethod
    def get_search_result(friend:str,search_result:ListViewWrapper)->(ListItemWrapper|None):
        '''查看顶部搜索列表里有没有名为friend的listitem,只能用来查找联系人,群聊,服务号,公众号
        Args:
            friend:搜索的内容,好友或群聊的备注,公众号服务号名称等
            search_result:微信主界面搜索内容后的结果列表,即Uielements内的Lists.SearchResult
        '''
        language=GlobalConfig.language
        if language=='简体中文':
            searh_content_label={'最近使用','联系人','群聊','服务号','公众号','最常使用'}
            xtable_label={'功能','最近使用','最常使用'}
        if language=='English':
            searh_content_label={'Recent used','Contacts','Groups','Service Accounts','Official Accounts','Most used'}
            xtable_label={'Features','Recent used','Most used'}
        if language=='繁體中文':
            searh_content_label={'最近使用','聯絡人','群組','服務賬號','官方賬號','最常使用'}
            xtable_label={'功能','最近使用','最常使用'}
        texts=[listitem.window_text() for listitem in search_result.children(control_type="ListItem")]
        listitems=search_result.children(control_type='ListItem')
        #正常好友群聊服务号公众号的class_name是mmui::SearchContentCellView
        if searh_content_label.intersection(texts):#交集
            listitems=[listitem for listitem in listitems if listitem.class_name()=="mmui::SearchContentCellView"]
            listitems=[listitem for listitem in listitems if listitem.window_text()==friend]
            if listitems:
                return listitems[0]
        if xtable_label.intersection(texts):#功能比如文件传输助手,微信支付的class_name是mmui::XTableCell
            listitems=search_result.children(control_type='ListItem',class_name="mmui::XTableCell")
            listitems=[listitem for listitem in listitems if listitem.window_text()==friend]
            if listitems:
                return listitems[0]
        return None

    @staticmethod
    def collapse_contact_manage(contacts_manage:WindowSpecification):
        '''
        用来逐级收起通讯录管理界面中每个分区:包括"朋友权限","标签","最近群聊"
        Args:
            contacts_manage:通讯录管理界面,即Uielements内的Independ_Window.ContactManagerWindow
        '''
        def get_next_item(listitem):
            '''获取当前listitem的下一个listitem,如果不是最后一个的话'''
            items=contacts_manage_list.children()
            for i in range(len(items)):
                if items[i]==listitem and i<len(items)-1:
                    return items[i+1]
            return None
        contacts_manage_list=contacts_manage.child_window(**Lists.ContactsManageList)
        friend_privacy_item=contacts_manage.child_window(**ListItems.FriendPrivacyListItem)
        tag_item=contacts_manage.child_window(**ListItems.TagListItem)
        recent_group_item=contacts_manage.child_window(**ListItems.RecentGroupListItem)
        contacts_manage_list.type_keys('{HOME}')
        if friend_privacy_item.exists(timeout=0.1):
            if contacts_manage_list.children()[3].class_name()!="mmui::ContactsManagerControlFolderCell":
                friend_privacy_item.click_input()
        if tag_item.exists(timeout=0.1):
            next_item=get_next_item(tag_item)
            if next_item is not None and next_item.class_name()!="mmui::ContactsManagerControlFolderCell":
                tag_item.click_input()
        if recent_group_item.exists(timeout=0.1):
            next_item=get_next_item(recent_group_item)
            if next_item is not None and next_item.class_name()!="mmui::ContactsManagerControlFolderCell":
                recent_group_item.click_input()

    @staticmethod
    def collapse_contacts(main_window:WindowSpecification,contact_list:ListViewWrapper):
        '''用来收起通讯录中每个分区:包括"新的朋友","群聊","企业微信联系人","联系人"等
        Args:
            main_window:切换到通讯录后的微信主界面
            contact_list:通讯录列表,即Uielements内的Lists.ContactsList
        '''
        #Contacts内每个方法都依赖于此，自上而下通过下一个的位置关系逐级收起
        def get_next_item(listitem):
            '''获取当前listitem的下一个listitem,如果不是最后一个的话'''
            items=contact_list.children()
            for i in range(len(items)):
                if items[i]==listitem and i<len(items)-1:
                    return items[i+1]
            return None
        newfriend_item=main_window.child_window(**ListItems.NewFriendListItem)
        group_item=main_window.child_window(**ListItems.SavedGroupsListIte)
        if version.parse(GlobalConfig.Version)>version.parse('4.1.11'):
            offAcc_item=main_window.child_window(**ListItems.offAndSerAccListItem)
            serAcc_item=main_window.child_window(**ListItems.offAndSerAccListItem)
        else:
            offAcc_item=main_window.child_window(**ListItems.OffAccListItem)
            serAcc_item=main_window.child_window(**ListItems.SerAccListItem)
        wecom_item=main_window.child_window(**ListItems.WeComContactsListItems)
        mycom_item=main_window.child_window(**ListItems.MyEnterPriseListItems)
        contact_item=main_window.child_window(**ListItems.ContactsListItem)
        contact_list.type_keys('{HOME}')
        if newfriend_item.exists(timeout=0.1):
            if contact_list.children()[2].class_name()!="mmui::ContactsCellGroupView":
                newfriend_item.click_input()
        if group_item.exists(timeout=0.1):
            next_item=get_next_item(group_item)
            if next_item is not None and next_item.class_name()!="mmui::ContactsCellGroupView":
                group_item.click_input()
        if offAcc_item.exists(timeout=0.1):
            next_item=get_next_item(offAcc_item)
            if next_item is not None and next_item.class_name()!="mmui::ContactsCellGroupView":
               offAcc_item.click_input()
        if serAcc_item.exists(timeout=0.1):
            next_item=get_next_item(serAcc_item)
            if next_item is not None and next_item.class_name()!="mmui::ContactsCellGroupView":
                serAcc_item.click_input()
        if wecom_item.exists(timeout=0.1):
            next_item=get_next_item(wecom_item)
            if next_item is not None and next_item.class_name()!="mmui::ContactsCellGroupView":
                wecom_item.click_input()
        if mycom_item.exists(timeout=0.1):
            next_item=get_next_item(mycom_item)
            if next_item is not None and next_item.class_name()!="mmui::ContactsCellGroupView":
                mycom_item.click_input()
        if contact_item.exists(timeout=0.1):
            next_item=get_next_item(contact_item)
            if next_item is not None and next_item.class_name()!="mmui::ContactsCellGroupView":
                contact_item.click_input()
    @staticmethod
    def select_chatList(main_window:WindowSpecification)->(ListItemWrapper|None):
        '''该方法用来选中主界面聊天区域最新一条非系统消息(系统消息不支持选中)'''
        main_window.restore()
        chatList=main_window.child_window(**Lists.FriendChatList)
        if not chatList.exists(timeout=0.2):
            print(f'非正常好友,无法选中消息!')
            return 
        SystemInfo={'mmui::ChatItemView','mmui::ChatSystemInfoItemView'}
        multiselect_item=main_window.child_window(**MenuItems.SelectMenuItem)
        activate_position=(chatList.rectangle().right-12,chatList.rectangle().mid_point().y)
        mouse.click(coords=activate_position)
        chatList.type_keys('{END}')
        while True:
            selected=[listitem for listitem in chatList.children(control_type='ListItem') if listitem.has_keyboard_focus()]
            if selected:
                if selected[0].class_name() not in SystemInfo:
                    ChatListSelectPos=MousePos(selected[0]).ChatListSelectPos
                    x,y=ChatListSelectPos#不是自己发的x默认在左边
                    is_mybubble=Tools.is_my_bubble(selected[0])#截图看看是不是自己发的消息
                    if is_mybubble:#是自己发的去点右边
                        x=MousePos(selected[0]).right-120
                    if MousePos(selected[0]).top>0:
                        y=MousePos(selected[0]).center_y
                    else:
                        y=MousePos(chatList).top+100
                    mouse.right_click(coords=(x,y))
                    multiselect_item.click_input()
                    mouse.click(coords=ChatListSelectPos)
                    break
            if not selected:
                break
            chatList.type_keys('{UP}')
        selected=[item for item in chatList.children(control_type='CheckBox')]
        if selected:
            return selected[-1]
        else:
            print(f'未能在该聊天界面中找到任何可选中的消息,请自行发送一条消息后再尝试!')
            return None
    
    @staticmethod
    def select_chatHistoryList(chat_history_window:WindowSpecification)->(ListItemWrapper|None):
        '''该方法用来在聊天记录窗口内选中最新一条消息(系统消息不支持选中)'''
        multiselect_item=chat_history_window.child_window(**MenuItems.SelectMenuItem)
        chat_history_list=chat_history_window.child_window(**Lists.ChatHistoryList)
        Tools.activate_chatHistoryList(chat_history_list)
        # 空列表、焦点丢失或系统消息循环时也必须能退出。
        deadline=time.monotonic()+5
        previous_id=object()
        tried_focus=False
        while time.monotonic()<deadline:
            items=chat_history_list.children(control_type='ListItem')
            focused=next((item for item in items if item.has_keyboard_focus()),None)
            if focused is not None:
                if focused.class_name()!='mmui::ChatItemView':
                    pos=MousePos(focused).ChatHistorySelectPos
                    mouse.right_click(coords=pos)
                    multiselect_item.click_input()
                    mouse.click(coords=pos)
                    selected=chat_history_list.children(control_type='CheckBox')
                    return selected[0] if selected else None
                # 等待焦点移动，避免在同一条系统消息上连续按键。
                runtime_id=focused.element_info.runtime_id
                if runtime_id!=previous_id:
                    chat_history_list.type_keys('{DOWN}')
                    previous_id=runtime_id
            elif items and not tried_focus:
                # HOME 后焦点可能仍在头像按钮上，只尝试一次进入消息列表。
                chat_history_list.type_keys('{DOWN}')
                tried_focus=True
            time.sleep(0.1)
        return None

    @staticmethod
    def find_Popover()->tuple[WindowSpecification,None]:
        def enum_cb(hwnd, _):
            cls=win32gui.GetClassName(hwnd)
            title=win32gui.GetWindowText(hwnd)
            if win32gui.IsWindowVisible(hwnd) and cls==target_class and title==target_title:
                matched_hwnds.append(hwnd)
        pop_over=None
        matched_hwnds=[]
        target_title='Weixin'
        target_class="Qt51514QWindowToolSaveBits"
        time.sleep(1)
        win32gui.EnumWindows(enum_cb, None)
        if matched_hwnds:
            pop_over=desktop.window(handle=matched_hwnds[0])
        return pop_over
    
    @staticmethod
    def match_duration(duration:str)->float:
        '''
        该方法用来将字符串类型的时间段转换为秒
        Args:
            duration:持续时间,格式为:'30s','1min','1h'
        '''
        if "s" in duration:
            try:
                duration=duration.replace('s','')
                duration=float(duration)
                return duration
            except Exception:
                return None
        elif 'min' in duration:
            try:
                duration=duration.replace('min','')
                duration=float(duration)*60
                return duration
            except Exception:
                return None
        elif 'h' in duration:
            try:
                duration=duration.replace('h','')
                duration=float(duration)*60*60
                return duration
            except Exception:
                return None
        else:
            return None

class Navigator():
    '''打开微信内一切能打开的界面'''
    @staticmethod
    def open_weixin(is_maximize:bool=None,window_size:tuple=None)->WindowSpecification:
        '''
        打开微信(微信需要提前登录)
        Args:
            is_maximize:微信界面是否全屏,默认不全屏
            window_size:微信主界面大小,默认(1000,100),可GlobalConfig.window_size=(width,height)全局控制
        '''
        
        if is_maximize is None:
            is_maximize=GlobalConfig.is_maximize
        if window_size is None:
            window_size=GlobalConfig.window_size
        if not Tools.is_weixin_running():
            raise NotStartError
        hwnd=Tools.get_weixin_hwnd()
        if not hwnd:raise NotFoundError
        main_window=desktop.window(handle=hwnd)
        if main_window.class_name()=='mmui::LoginWindow':
            raise NotLoginError
        if main_window.class_name()=='mmui::MainWindow':
            main_window.restore()
            # 4.15以上版本微信好友的朋友圈被合并到主界面右侧,如果打开时有那么点击关闭掉,不然会影响后续操作
            close_button=main_window.child_window(**Buttons.CloseButton)
            if close_button.exists(timeout=0.1):
                close_button.click()
                main_window.restore()
            win32gui.SetWindowPos(hwnd,win32con.HWND_TOPMOST, 
            0, 0,window_size[0],window_size[1],win32con.SWP_NOMOVE)
            window_width,window_height=window_size[0],window_size[1]
            screen_width,screen_height=win32api.GetSystemMetrics(win32con.SM_CXSCREEN),win32api.GetSystemMetrics(win32con.SM_CYSCREEN)
            new_left=(screen_width-window_width)//2
            new_top=(screen_height-window_height)//2
            if screen_width!=window_width:
                #移动窗口到屏幕中央
                win32gui.MoveWindow(hwnd,new_left,new_top,window_width,window_height,True)
            ###############################
            if is_maximize:
                #需要使用win32gui.SendMessage全屏,main_window.maximize不管用
                win32gui.SendMessage(hwnd, win32con.WM_SYSCOMMAND, win32con.SC_MAXIMIZE,0)
            if not is_maximize:
                win32gui.SendMessage(hwnd, win32con.WM_SYSCOMMAND, win32con.SC_RESTORE,0)
            offline_button=main_window.child_window(**Buttons.OffLineButton)
            if offline_button.exists(timeout=0.1):
                main_window.close()
                raise NetWorkError('当前网络不可用,无法进行UI自动化!')
            Tools.cancel_pin(main_window)
            return main_window

    @staticmethod
    def connect_weixin()->(WindowSpecification|None):
        '''
        不打开微信的方式下连接到微信,
        注意,使用快捷键或点击关闭后使用该方法连接到的是不包含完整UI树的微信(微信前台可见或最小化才可以获取完整UI树)
        Examples:
            ```
            from pyweixin import Navigator,Tools,GlobalConfig
            main_window=Navigator.connet_weixin()
            #xxx 进行其他操作 比如根据窗口名获取昵称,4.1.15.11支持
            nickname=main_window.window_text()
            print(f'昵称是 {nickname} ')
            GlobalConfig.window_size=(800,800)
            main_window=Tools.move_window_to_center(Window_handle=main_window.handle)
            # 进行后续其他操作
            ```
        Returns:
            main_window:微信窗口(最小化或前台可见才包含完整UI树)
        '''
        if not Tools.is_weixin_running():raise NotStartError
        hwnd=Tools.get_weixin_hwnd()
        if not hwnd:raise NotFoundError
        main_window=desktop.window(handle=hwnd)
        if main_window.class_name()=='mmui::MainWindow':return main_window
        if main_window.class_name()=='mmui::LoginWindow':raise NotLoginError
        return None
   
    @staticmethod
    def capture_Login_QRCode(img_path:str)->bool:
        '''
        该方法用来保存微信登录二维码
        Args:
            img_path:登录二维码的图片路径,xxx.png
        Returns:
            is_saved:图片是否保存到了本地
        '''
        is_saved=False
        is_running=Tools.is_weixin_running()
        if not is_running:#微信不在运行,主界面看不到窗口，需要先启动
            exe_path=Tools.where_weixin()
            os.startfile(exe_path)
        login_window=desktop.window(**Login_window.LoginWindow)
        if not login_window.exists(timeout=6):
            print('无法连接到登录窗口,可能是微信正在运行,请退出登录重试!')
            return is_saved
        login_window.restore()
        switch_texts=[{'control_type':'Text','title':'切换账号'},{'control_type':'Text','title':'Switch Account'},{'control_type':'Text','title':'切換賬號'}]
        for element in switch_texts:#挨个试一遍
            switch_text=login_window.child_window(**element)
            if switch_text.exists(timeout=0.2):
                switch_text.click_input()
        login_window.wait(wait_for='ready',timeout=2)
        code_image=login_window.capture_as_image()
        code_image.save(img_path)
        is_saved=True
        print(f'二维码5分钟内有效,请尽快扫码登录,注意不要关闭登录窗口,否则需要重新获取！')
        return is_saved

    @staticmethod
    def find_friend_in_SessionList(friend:str,is_maximize:bool=None,search_pages:int=None)->tuple[bool,WindowSpecification]:
        '''
        该方法用于在会话列表中寻找好友(非公众号)。
        Args:
            friend:好友或群聊备注名称,需提供完整名称
            is_maximize:微信界面是否全屏,默认不全屏
            search_pages:在会话列表中查询查找好友时滚动列表的次数,默认为5,一次可查询5-12人,为0时,直接从顶部搜索栏搜索好友信息打开聊天界面
        Returns:
            (is_find,main_window):is_find:是否在会话列表中找到了好友,main_window:微信主界面
        '''
        def select_in_sessionList(friend):
            '''
            用来返回会话列表中automation_id为friend的ListItem项是否为最后一项
            最后一项就不点了,直接返回is_find=False顶部搜索
            '''
            is_last=False
            friend_button=None
            listItems=session_list.children(control_type='ListItem')
            for i in range(len(listItems)):
                #listitem的automation_id是固定的session_item_好友名称
                name=listItems[i].automation_id().replace('session_item_','')
                if name==friend:
                    friend_button=listItems[i]
                    break
            if i==len(listItems)-1:
                is_last=True
            return friend_button,is_last

        if is_maximize is None:
            is_maximize=GlobalConfig.is_maximize
        is_find=False
        main_window=Navigator.open_weixin(is_maximize=is_maximize)
        #先看看当前微信右侧界面是不是聊天界面可能存在不是聊天界面的情况比如是纯白色的微信的icon
        chats_button=main_window.child_window(**SideBar.Weixin)
        session_list=main_window.child_window(**Main_window.SessionList)
        if not session_list.exists():
            chats_button.click_input()
        if not session_list.is_visible():
            chats_button.click_input()
        current_chat_label=Texts.CurrentChatNameText#右上角顶部的好友名称
        current_chat_label['title']=friend
        current_chat=main_window.child_window(**current_chat_label)
        if current_chat.exists(timeout=0.1):
        #如果当前主界面聊天界面顶部的名称为好友名称，is_find为True,直接返回此时主界面
            is_find=True
            return is_find,main_window
        else:
            listItems=session_list.children(control_type='ListItem')
            if listItems:
                session_list.type_keys("{HOME}")
                for _ in range(search_pages):
                    time.sleep(0.1)
                    friend_button,is_last=select_in_sessionList(friend)
                    if friend_button is not None:
                        if not is_last:
                            friend_button.click_input()
                            is_find=current_chat.exists(timeout=0.1)  
                        break
                    else:
                        session_list.type_keys("{PGDN}")
                session_list.type_keys("{HOME}")
            return is_find,main_window

    @staticmethod
    def open_collections(is_maximize:bool=None)->WindowSpecification:
        '''
        该方法用于打开收藏界面
        Args:
            is_maximize:微信界面是否全屏,默认不全屏。
        '''
        if is_maximize is None:
            is_maximize=GlobalConfig.is_maximize
        main_window=Navigator.open_weixin(is_maximize=is_maximize)
        main_window.child_window(**SideBar.Collections).click_input()
        return main_window
    
    @staticmethod
    def open_note(is_maximize:bool=None,close_weixin:bool=None)->WindowSpecification:
        '''
        该方法用于打开新建笔记界面
        Args:
            is_maximize:微信界面是否全屏,默认不全屏。
        '''
        if is_maximize is None:
            is_maximize=GlobalConfig.is_maximize
        if close_weixin is None:
            close_weixin=GlobalConfig.close_weixin
        main_window=Navigator.open_weixin(is_maximize=is_maximize)
        main_window.child_window(**SideBar.Collections).click_input()
        side_list=main_window.child_window(**Lists.CollectionLeftList)
        side_list.children(control_type='ListItem')[0].click_input()
        NoteWindow=Tools.move_window_to_center(Window=Windows.NoteWindow)
        if close_weixin:
            main_window.close()
        return NoteWindow

    @staticmethod
    def close_wx_chrome_windows():
        wx_chrome_windows=desktop.windows(**Independent_window.MiniProgramWindow)
        if wx_chrome_windows:
            for window in wx_chrome_windows:window.close()
    
    @staticmethod
    def open_chatinfo(friend:str,is_maximize:bool=None,search_pages:int=None)->tuple[WindowSpecification,WindowSpecification]:
        '''
        该方法用来打开好友或群聊的聊天信息界面,即在聊天界面中点击···后右侧弹出的界面
        Args:
            friend:好友或群聊名称
            is_maximize:微信界面是否全屏,默认不全屏
        Returns:
            (chatinfo_pane,main_window):聊天信息界面,主界面
        '''
        if is_maximize is None:
            is_maximize=GlobalConfig.is_maximize
        if search_pages is None:
            search_pages=GlobalConfig.search_pages
        main_window=Navigator.open_dialog_window(friend=friend,is_maximize=is_maximize,search_pages=search_pages)
        chatinfo_button=main_window.child_window(**Buttons.ChatInfoButton)
        #三种情况,非好友,好友.群聊
        if not chatinfo_button.exists(timeout=0.2):
            main_window.close()
            raise NotFriendError(f'非正常好友或群聊！无法打开该好友或群聊的聊天信息界面')
        else: 
            if not Tools.is_group_chat(main_window):
                chatinfo_pane=main_window.child_window(auto_id='single_chat_info_view',control_type='Group')     
            else:
                chatinfo_pane=main_window.child_window(class_name='mmui::ChatRoomMemberInfoView',control_type='Group')
            if not chatinfo_pane.exists(timeout=0.2):
                chatinfo_button.click_input()
            return chatinfo_pane,main_window
            
    @staticmethod
    def open_my_profile(is_maximize:bool=None)->tuple[WindowSpecification,WindowSpecification]:
        '''
        该方法用来打开个人简介界面
        Args:
            is_maximize:微信界面是否全屏,默认不全屏。
        Returns:
            (profile_pane,main_window):个人简介界面和微信主界面
        '''
        if is_maximize is None:
            is_maximize=GlobalConfig.is_maximize
        main_window=Navigator.open_weixin(is_maximize=is_maximize)
        main_window.child_window(**Buttons.WeixinButton).click_input()
        nickname_button=main_window.child_window(**Buttons.ContactHeadButon)
        if nickname_button.exists(timeout=0.3):
            nickname_button.click_input()
        else:
            weixin_button=main_window.child_window(**SideBar.Weixin)
            coords=MousePos(weixin_button).AvatarPos
            mouse.click(coords=coords)
        profile_pane=Tools.find_Popover()
        return profile_pane,main_window

    @staticmethod 
    def open_friend_profile(friend:str,is_maximize:bool=None,search_pages:int=None)->tuple[WindowSpecification,WindowSpecification]:
        '''
        该方法用来打开好友的个人简介界面
        Args:
            friend:好友名称
            search_pages:在会话列表中查找好友时滚动列表的次数,默认为5,一次可查询5-12人,为0时,直接从顶部搜索栏搜索好友信息打开聊天界面
            is_maximize:微信界面是否全屏,默认不全屏。
        '''
        if is_maximize is None:
            is_maximize=GlobalConfig.is_maximize
        if search_pages is None:
            search_pages=GlobalConfig.search_pages
        chatinfo_pane,main_window=Navigator.open_chatinfo(friend=friend,is_maximize=is_maximize,search_pages=search_pages)
        friend_button=chatinfo_pane.child_window(title=friend,control_type='Button')
        old_version=version.parse(GlobalConfig.Version)<version.parse('4.1.9')#比4.1.9版本低
        if Tools.is_group_chat(main_window):
            chatinfo_button=main_window.child_window(**Buttons.ChatInfoButton)
            chatinfo_button.click_input()
            main_window.close()
            raise NotFriendError(f'此为群聊,非好友,无法打开个人简介界面!')
        if friend_button.exists(timeout=3):
            #好友头像按钮
            headview_button=friend_button.children(control_type='Button')[0]
            click_pos=MousePos(headview_button).FriendProfilePos
            mouse.click(coords=click_pos)
            if not old_version:
                profile_pane=desktop.window(**Windows.PopUpProfileWindow)
            else:
                profile_pane=main_window.window(**Windows.PopUpProfileWindow)
            return profile_pane,main_window
        
    @staticmethod
    def open_friend_moments(friend:str,search_pages:int=None,is_maximize:bool=None)->tuple[WindowSpecification,WindowSpecification]:
        '''
        该方法用来打开好友朋友圈,注意
        Args:
            friend:好友备注
            is_maximize:微信界面是否全屏,默认不全屏
        Returns:
            (moments_window,main_window,seperate):好友朋友圈窗口,微信主界面窗口,好友朋友圈窗口是否独立显示
        '''
        if is_maximize is None:
            is_maximize=GlobalConfig.is_maximize
        if search_pages is None:
            search_pages=GlobalConfig.search_pages
        Navigator.close_wx_chrome_windows()
        seperate=False#是否独立于微信在桌面上显示
        profile_pane,main_window=Navigator.open_friend_profile(friend=friend,is_maximize=is_maximize,search_pages=search_pages)
        moments_text=profile_pane.child_window(**Texts.MomentsText)
        moments_text.parent().parent().descendants(control_type='Button')[0].click_input()
        moments_window=desktop.window(**Windows.MomentsWindow)
        #4.1.8及以下的好友朋友圈和公开朋友圈共用一个独立窗口
        if version.parse(GlobalConfig.Version)<=version.parse('4.1.8'):
            seperate=True
            moments_window=Tools.move_window_to_center(Window=Windows.MomentsWindow)
            return moments_window,main_window,seperate
        #4.1.9以上的好友朋友圈和主界面是在一个窗口内的
        else:
            #把右边包含朋友圈的主界面重新移到中间去
            main_window=Tools.move_window_to_center(Window_handle=main_window.handle)
            #朋友圈窗口,可能是在微信内,也可能是独立显示
            moments_window=main_window.child_window(class_name="Chrome_WidgetWin_0",
            control_type="Pane",found_index=0)
            if not moments_window.exists(timeout=1):#不是主界面的child说明是独立显示在桌面上的
                seperate=True
                moments_window=desktop.window(**{"class_name":"Chrome_WidgetWin_0",
                "control_type":"Window"})
                #保证朋友圈窗口高度与微信窗口一直,宽度在一半左右,不能太宽,不然图片头像等位置都不准确了
                win32gui.SetWindowPos(moments_window.handle,win32con.HWND_TOPMOST, 
                0, 0,int(0.6*GlobalConfig.window_size[0]),GlobalConfig.window_size[1],win32con.SWP_NOMOVE)
            return moments_window,main_window,seperate

    @staticmethod
    def open_moments(is_maximize:bool=None,close_weixin:bool=None)->WindowSpecification:
        '''
        该方法用于打开微信朋友圈
        Args:
            is_maximize:微信界面是否全屏,默认不全屏。
            close_weixin:任务结束后是否关闭微信,默认关闭。
        '''
        if is_maximize is None:
            is_maximize=GlobalConfig.is_maximize
        if close_weixin is None:
            close_weixin=GlobalConfig.close_weixin
        main_window=Navigator.open_weixin(is_maximize=is_maximize)
        discovery_button=main_window.child_window(**SideBar.Discovery)
        if discovery_button.exists(timeout=0.1):discovery_button.click_input()
        main_window.child_window(**SideBar.Moments).double_click_input()
        moments_window=Tools.move_window_to_center(Independent_window.MomentsWindow)
        if close_weixin:main_window.close()
        return moments_window
    
    @staticmethod
    def open_channels(is_maximize:bool=None,seperate:bool=False,close_weixin:bool=None)->WindowSpecification|None:
        '''
        该方法用于打开微信视频号
        Args:
            is_maximize:微信界面是否全屏,默认不全屏。
            seperate:是否独立显示视频号窗口,默认为False。
            close_weixin:任务结束后是否关闭微信,默认关闭。
        Returns:
            channels_window:视频号窗口
        '''
        if is_maximize is None:
            is_maximize=GlobalConfig.is_maximize
        if close_weixin is None:
            close_weixin=GlobalConfig.close_weixin
        if seperate:Navigator.close_wx_chrome_windows()
        main_window=Navigator.open_weixin(is_maximize=is_maximize)
        discovery_button=main_window.child_window(**SideBar.Discovery)
        if discovery_button.exists(timeout=0.3):#左侧是发现按钮
            discovery_button.click_input()
            channels_item=main_window.child_window(**SideBar.Channels)
            if not channels_item.exists(timeout=0.3):print('还未使用过视频号,需在手机端设置发现页管理中设置!');return 
            channels_item.click_input()
            try:
                #等待视频号加载完毕
                document=main_window.child_window(control_type='Document',title='视频号',auto_id="RootWebArea",found_index=0)
                document.wait(timeout=10,wait_for='visible')
                if not seperate:return main_window
                if seperate:
                    channels_item.double_click_input()
                    channels_window=Tools.move_window_to_center(Independent_window.ChannelsWindow)
                    Tools.cancel_pin(channels_window)
                    if close_weixin:main_window.close()
                    return channels_window
            except Exception:
                raise ValueError(f'视频号未能成功打开,请检查网络!')
        else:
            channels_button=main_window.child_window(**Buttons.ChannelButton)
            if not channels_button.exists(timeout=0.3):print('还未使用过视频号,需在手机端设置发现页管理中设置!');return 
            channels_button.click_input()
            channels_window=Tools.move_window_to_center(Independent_window.ChannelsWindow)
            return channels_window
     
    
    @staticmethod
    def open_search(is_maximize:bool=None,seperate:bool=False,window_maximize:bool=None,close_weixin:bool=None)->WindowSpecification:
        '''
        该方法用于打开微信搜一搜
        Args:
            is_maximize:微信界面是否全屏,默认不全屏。
            seperate:搜一搜窗口是否独立显示,默认不独立
            close_weixin:任务结束后是否关闭微信,默认关闭
        Returns:
            search_window:搜一搜窗口
        '''
        if is_maximize is None:
            is_maximize=GlobalConfig.is_maximize
        if window_maximize is None:
            window_maximize=GlobalConfig.window_maximize
        if close_weixin is None:
            close_weixin=GlobalConfig.close_weixin
        if seperate:Navigator.close_wx_chrome_windows()
        main_window=Navigator.open_weixin(is_maximize=is_maximize)
        discovery_button=main_window.child_window(**SideBar.Discovery)
        if discovery_button.exists(timeout=0.3):
            discovery_button.click_input()
            search_item=main_window.child_window(**SideBar.Search)
            if not search_item.exists(timeout=0.2):print('还未使用过搜一搜,需在手机端发现页管理中设置!');return 
            search_item.click_input()
            try:
                #等待搜一搜加载完毕
                document=main_window.child_window(control_type='Document',title='Search',auto_id="RootWebArea",found_index=0)
                document.wait(timeout=10,wait_for='visible')
                if not seperate:return main_window
                if seperate:
                    search_item.double_click_input()
                    search_window=Tools.move_window_to_center(Independent_window.SearchWindow)
                    Tools.cancel_pin(search_window)
                    if close_weixin:main_window.close()
                    return search_window
            except Exception:
                raise ValueError(f'搜一搜未能成功打开,请检查网络!')
        else:
            search_button=main_window.child_window(**Buttons.ChannelButton)
            if not search_button.exists(timeout=0.2):print('还未使用过搜一搜,需在手机端发现页管理中设置!');return 
            search_button.click_input()
            search_window=Tools.move_window_to_center(Independent_window.SearchWindow)
            return search_window
             

    @staticmethod
    def open_miniprogram_pane(is_maximize:bool=None,seperate:bool=False,close_weixin:bool=None)->WindowSpecification:
        '''
        该方法用来打开小程序面板
        Args:
            is_maximize:微信界面是否全屏,默认不全屏。
            seperate:小程序面板是否独立显示
            close_weixin:任务结束后是否关闭微信,默认关闭
        Returns:
            miniprogram_pane:小程序面板窗口

        '''
        if is_maximize is None:
            is_maximize=GlobalConfig.is_maximize
        if close_weixin is None:
            close_weixin=GlobalConfig.close_weixin
        if seperate:Navigator.close_wx_chrome_windows()
        main_window=Navigator.open_weixin(is_maximize=is_maximize)
        discovery_button=main_window.child_window(**SideBar.Discovery)
        if discovery_button.exists(timeout=0.3):
            discovery_button.click_input()
            miniprogram_item=main_window.child_window(**SideBar.MiniProgram)
            if not miniprogram_item.exists(timeout=0.2):print('还未使用过搜一搜,需在手机端发现页管理中设置!');return 
            miniprogram_item.click_input()
            #4.1.12后UI名称变化:小程序面板->小程序
            try:
                #等待搜一搜加载完毕
                document=main_window.child_window(control_type='Document',title='小程序',auto_id="RootWebArea",found_index=0)
                document.wait(timeout=10,wait_for='visible')
                if not seperate:return main_window
                if seperate:
                    miniprogram_item.double_click_input()
                    miniprogram_window=Tools.move_window_to_center(Independent_window.MiniProgramWindow)
                    Tools.cancel_pin(miniprogram_window)
                    if close_weixin:main_window.close()
                    return miniprogram_window
            except Exception:
                raise ValueError(f'小程序面板未能成功打开,请检查网络!')
        else:
            miniprogram_button=main_window.child_window(**Buttons.MiniProgramButton)
            if not miniprogram_button.exists(timeout=0.2):print('还未使用过搜一搜,需在手机端发现页管理中设置!');return 
            miniprogram_button.click_input()
            miniprogram_window=Tools.move_window_to_center(Independent_window.MiniProgramWindow)
            return miniprogram_window

    @staticmethod
    def open_settings(is_maximize:bool=None,close_weixin:bool=None)->WindowSpecification:
        '''
        该方法用来打开微信设置界面
        Args:
            is_maximize:微信界面是否全屏,默认不全屏。
            close_weixin:任务结束后是否关闭微信,默认关闭
        Returns:
            settings_window:微信设置窗口
        '''   
        if is_maximize is None:
            is_maximize=GlobalConfig.is_maximize
        if close_weixin is None:
            close_weixin=GlobalConfig.close_weixin
        main_window=Navigator.open_weixin(is_maximize=is_maximize)
        main_window.child_window(**SideBar.More).click_input()
        main_window.child_window(**Buttons.SettingsButton).click_input()
        settings_window=Tools.move_window_to_center(Independent_window.SettingsWindow)        
        if close_weixin:
            main_window.close() 
        return settings_window
    
    @staticmethod
    def open_contacts(is_maximize:bool=None)->tuple[ListViewWrapper,WindowSpecification]:
        '''
        该方法用于打开微信通信录界面
        Args:
            is_maximize:微信界面是否全屏,默认不全屏
        Returns:
            (contact_list,main_window):通讯录列表与微信主界面
        '''
        if is_maximize is None:
            is_maximize=GlobalConfig.is_maximize
        main_window=Navigator.open_weixin(is_maximize=is_maximize)
        main_window.child_window(**SideBar.Contacts).click_input()
        contacts_list=main_window.child_window(**Lists.ContactsList)
        contacts_list.type_keys('{HOME}')
        return contacts_list,main_window

    @staticmethod
    def open_contacts_manage(is_maximize:bool=None,window_maximize:bool=None,close_weixin:bool=None)->WindowSpecification:
        '''
        该方法用于打开微信通讯录管理界面
        Args:
            is_maximize:微信界面是否全屏,默认不全屏
            window_maximize:打开的通讯录管理窗口是否全屏,默认不全屏
            close_weixin:任务结束后是否关闭微信,默认关闭
        '''
        if is_maximize is None:
            is_maximize=GlobalConfig.is_maximize
        if close_weixin is None:
            close_weixin=GlobalConfig.close_weixin
        contact_list,main_window=Navigator.open_contacts(is_maximize=is_maximize)
        contact_list.children()[0].click_input()
        contact_manager=Tools.move_window_to_center(Independent_window.ContactManagerWindow)
        if window_maximize:
            win32gui.SendMessage(contact_manager.handle, win32con.WM_SYSCOMMAND, win32con.SC_MAXIMIZE, 0)
        if close_weixin:
            main_window.close()
        return contact_manager
    
    @staticmethod
    def open_chatfiles(is_maximize:bool=None,window_maximize:bool=None,close_weixin:bool=None)->WindowSpecification:
        '''
        该方法用来打开微信聊天文件。
        Args:
            is_maximize:微信界面是否全屏,默认不全屏
            window_maximize:打开的聊天文件窗口是否全屏,默认不全屏
            close_weixin:任务结束后是否关闭微信,默认关闭
        '''   
        if is_maximize is None:
            is_maximize=GlobalConfig.is_maximize
        if close_weixin is None:
            close_weixin=GlobalConfig.close_weixin
        if window_maximize is None:
            window_maximize=GlobalConfig.window_maximize
        main_window=Navigator.open_weixin(is_maximize=is_maximize)
        main_window.child_window(**SideBar.More).click_input()#点击更多按钮
        chatfiles_button=main_window.child_window(**Buttons.ChatFilesButton)
        chatfiles_button.click_input()
        chatfiles_window=Tools.move_window_to_center(Independent_window.ChatFilesWindow)
        if window_maximize:
            win32gui.SendMessage(chatfiles_window.handle, win32con.WM_SYSCOMMAND, win32con.SC_MAXIMIZE, 0)
        if close_weixin:
            main_window.close() 
        return chatfiles_window
    
    @staticmethod
    def search_friend(friend:str,is_maximize:bool=None)->WindowSpecification:
        '''
        该方法用来直接在微信顶部搜索并切换至好友的对话框
        Args:
            friend:好友或群聊备注
            is_maximize:微信界面是否全屏,默认不全屏
        Returns:
            main_window:切换为好友聊天窗口后的main_window:微信主界面
        '''
        if is_maximize is None:
            is_maximize=GlobalConfig.is_maximize
        main_window=Navigator.open_weixin(is_maximize=is_maximize)
        main_window.child_window(**SideBar.Weixin).click_input() 
        #先看看当前聊天界面是不是好友的聊天界面
        current_chat_label=Texts.CurrentChatNameText#主界面顶部的好友名称
        current_chat_label['title']=friend
        current_chat=main_window.child_window(**current_chat_label)
        #如果当前主界面聊天界面顶部的名称为好友名称，直接返回结果
        if current_chat.exists(timeout=0.2):
            return main_window
        else:#否则直接从顶部搜索栏出搜索结果
            pyautogui.hotkey('ctrl','f')
            search_edits=main_window.descendants(**Main_window.Search)
            search_edit=search_edits[1] if len(search_edits)==2 else search_edits[0]
            search_edit.set_text(friend)
            try:
                search_results=main_window.child_window(**Lists.SearchResult).wait(wait_for='ready',timeout=3)#搜索结果列表
                search_result=Tools.get_search_result(friend=friend,search_result=search_results)
                search_mobile=search_results.children(**ListItems.MobileSearchListItem)#绿色的网络查找手机/QQ号选项
            except Exception:
                search_result=None
                search_mobile=None
            if search_result and search_mobile:#有搜索结果有网络查找qq号手机号选项，优先点击搜索结果
                search_result.click_input()
                return main_window
            if search_result and not search_mobile:#有搜索结果没有网络查找qq号手机号选项
                search_result.click_input()
                return main_window
            if not search_result and search_mobile:#没有搜索结果，有网络查找qq号手机号选项
                search_mobile[0].click_input()
                add_friend_window=desktop.window(**Windows.AddfriendWindow)
                send_msg_button=add_friend_window.child_window(**Buttons.SendMessageButton)
                if send_msg_button.exists(timeout=2):#有发送消息按钮说明不是新朋友不需要添加
                    send_msg_button.click_input()
                    add_friend_window.close()
                else:
                    add_friend_window.close()
                    main_window.close()
                    raise NoSuchFriendError
                return main_window
            if not search_result and not search_mobile:#没有搜索结果也没有绿色网络查找qq/手机号选项
                main_window.close()
                raise NoSuchFriendError

    @staticmethod                    
    def open_dialog_window(friend:str,select:bool=False,is_maximize:bool=None,search_pages:int=None)->WindowSpecification: 
        '''
        该方法用于打开某个好友(非公众号)的聊天窗口
        Args:
            friend:好友或群聊备注名称,需提供完整名称
            select:是否选中最新一条消息,开启多选状态
            is_maximize:微信界面是否全屏,默认不全屏
            search_pages:在会话列表中查询查找好友时滚动列表的次数,默认为5,一次可查询5-12人,当search_pages为0时,直接从顶部搜索栏搜索好友信息打开聊天界面
        Returns:
            main_window:切换为好友聊天窗口后的main_window:微信主界面
        '''
        if is_maximize is None:
            is_maximize=GlobalConfig.is_maximize
        if search_pages is None:
            search_pages=GlobalConfig.search_pages
        if not isinstance(friend,str):
            raise ValueError(f'好友备注必须是字符串!')
        if not friend:
            raise ValueError(f'好友备注不能为空!')
        #如果search_pages不为0,即需要在会话列表中滚动查找时，使用find_friend_in_SessionList方法找到好友,并点击打开对话框
        if search_pages:
            is_find,main_window=Navigator.find_friend_in_SessionList(friend=friend,is_maximize=is_maximize,search_pages=search_pages)
            #is_find为True,即说明find_friend_in_SessionList找到了聊天窗口,直接返回结果
            if is_find:
                if select:Tools.select_chatList(main_window)
                return main_window
            #is_find为False没有在会话列表中找到好友,在顶部搜索栏中搜索好友
            main_window=Navigator.search_friend(friend=friend,is_maximize=is_maximize)
            if select:Tools.select_chatList(main_window)
            return main_window
        else: #searchpages为0，在顶部搜索栏中搜索好友
            main_window=Navigator.search_friend(friend=friend,is_maximize=is_maximize)
            if select:Tools.select_chatList(main_window)
            return main_window
    
    @staticmethod
    def open_seperate_dialog_window(friend:str,select:bool=False,is_maximize:bool=None,window_minimize:bool=False,close_weixin:bool=None)->tuple[WindowSpecification|None]:
        '''
        该方法用于单独打开某个好友(非公众号)的聊天窗口(主要用于监听消息)
        Args:
            friend:好友或群聊备注名称,需提供完整名称
            select:是否选中最新一条消息,开启多选状态
            is_maximize:微信界面是否全屏,默认不全屏
            window_minimize:独立聊天窗口是否最小化(监听消息方便),默认不最小
            search_pages:在会话列表中查询查找好友时滚动列表的次数,默认为5,一次可查询5-12人,当search_pages为0时,直接从顶部搜索栏搜索好友信息打开聊天界面
            close_weixin:打开独立窗口后关闭微信
        Returns:
            dialog_window:与好友的聊天窗口
        '''
        def get_search_result(friend:str,search_result:ListViewWrapper)->(ListItemWrapper|None):
            '''查看顶部搜索列表里有没有名为friend的listitem,只能用来查找联系人,群聊,服务号,公众号
            Args:
                friend:搜索的内容,好友或群聊的备注,公众号服务号名称等
                search_result:微信主界面搜索内容后的结果列表,即Uielements内的Lists.SearchResult
            '''
            texts=[listitem.window_text() for listitem in search_result.children(control_type="ListItem")]
            listitems=search_result.children(control_type='ListItem')
            #正常好友群聊服务号公众号的class_name是mmui::SearchContentCellView
            if contact_label.intersection(texts):#交集
                listitems=[listitem for listitem in listitems if listitem.class_name()=="mmui::SearchContentCellView"]
                listitems=[listitem for listitem in listitems if listitem.window_text()==friend]
                if listitems:
                    return listitems[0],True
            
            if not_contact_label.intersection(texts):#交集
                listitems=[listitem for listitem in listitems if listitem.class_name()=="mmui::SearchContentCellView"]
                listitems=[listitem for listitem in listitems if listitem.window_text()==friend]
                if listitems:
                    return listitems[0],False
                
            if xtable_label.intersection(texts):#功能比如文件传输助手,微信支付的class_name是mmui::XTableCell
                listitems=search_result.children(control_type='ListItem',class_name="mmui::XTableCell")
                listitems=[listitem for listitem in listitems if listitem.window_text()==friend]
                if listitems:
                    return listitems[0],True
            return None   

        if is_maximize is None:
            is_maximize=GlobalConfig.is_maximize
        if close_weixin is None:
            close_weixin=GlobalConfig.close_weixin
        language=GlobalConfig.language
        if language=='简体中文':
            contact_label={'最近使用','联系人','群聊','最常使用'}
            not_contact_label={'服务号','公众号'}
            xtable_label={'功能'}
        if language=='English':
            contact_label={'Recent used','Contacts','Groups','Most used'}
            not_contact_label={'Service Accounts','Official Accounts'}
            xtable_label={'Features'}
        if language=='繁體中文':
            contact_label={'最近使用','聯絡人','群組','最常使用'}
            not_contact_label={'服務賬號','官方賬號'}
            xtable_label={'功能'}
        main_window=Navigator.open_weixin(is_maximize=is_maximize)
        main_window.child_window(**SideBar.Weixin).click_input()
        session_list=main_window.child_window(**Main_window.SessionList)
        pyautogui.hotkey('ctrl','f')
        search_edits=main_window.descendants(control_type='Edit')
        search_edit=search_edits[1] if len(search_edits)==2 else search_edits[0]
        search_edit.set_text(friend)
        try:
            search_results=main_window.child_window(**Lists.SearchResult).wait(wait_for='ready',timeout=2)#搜索结果列表
            search_result,is_contact=get_search_result(friend=friend,search_result=search_results)
        except Exception:
            search_result=None 
        if search_result is not None:
            search_result.click_input()
            time.sleep(2)
            if is_contact:
                selected_items=[listitem for listitem in session_list.children(control_type='ListItem') if listitem.is_selected()]
                if selected_items:
                    selected_items[0].double_click_input()
                # else: 主界面已经显示该好友(session_list 没有 selected 项),
                # 跳过 double_click 直接 fall through 到 move_window_to_center
            dialog_window=Tools.move_window_to_center(Window={'class_name':'mmui::ChatSingleWindow','title':f'{friend}','found_index':0})
            if select and dialog_window is not None:Tools.select_chatList(dialog_window)
            if window_minimize and dialog_window is not None:
                win32gui.SendMessage(dialog_window.handle, win32con.WM_SYSCOMMAND, win32con.SC_MINIMIZE, 0)
            if close_weixin:main_window.close()
            return dialog_window
        else:#搜索结果栏中没有关于传入参数friend好友昵称或备注的搜索结果，关闭主界面,引发NosuchFriend异常
            main_window.close()
            raise NoSuchFriendError
    @staticmethod
    def open_chatSearch_window(keyword:str,window_maximize:bool=None,is_maximize:bool=None,close_weixin:bool=None)->tuple[WindowSpecification,WindowSpecification]:
        '''
        该方法用来在微信顶部搜索关键字然后打开聊天记录搜索窗口
        Args:
            keyword:聊天记录关键字
            is_maximize:微信界面是否全屏，默认不全屏
            close_weixin:任务结束后是否关闭微信，默认关闭
        Returns:
            (chat_history_window,main_window):聊天记录搜索窗口,微信主界面
        '''
        if window_maximize is None:
            window_maximize=GlobalConfig.window_maximize
        if is_maximize is None:
            is_maximize=GlobalConfig.is_maximize
        if close_weixin is None:
            close_weixin=GlobalConfig.close_weixin
        chat_history_window=None
        main_window=Navigator.open_weixin(is_maximize=is_maximize)
        main_window.child_window(**SideBar.Weixin).click_input()
        search_edits=main_window.descendants(**Main_window.Search)
        search_edit=search_edits[1] if len(search_edits)==2 else search_edits[0]
        search_edit.click_input()
        search_edit.set_text(keyword)
        search_results=main_window.child_window(title='',control_type='List')
        search_results.wait(wait_for='ready',timeout=1)
        chat_history_label=search_results.child_window(**ListItems.ChatHistoryListItem)
        #微信搜索相关好友后会显示共同群聊，如果搜索结果中有群聊这个灰色标签的ListItem，说明有共同群聊
        if not chat_history_label.exists(timeout=0.5):
            print(f'无 {keyword} 相关的聊天记录!')
        else:
            if not chat_history_label.is_visible():
                rectangle=search_results.rectangle()
                mouse.scroll(coords=(rectangle.mid_point().x,rectangle.mid_point().y),wheel_dist=-100)
            #只有当共同群聊数量大于4时候微信才会将其收起，此时有一个名为查看全部(\d+)的按钮
            next_item=Tools.get_next_item(search_results,chat_history_label)
            next_item.click_input()
            chat_history_window=Tools.move_window_to_center(Windows.SearchChatHistoryWindow)
            if window_maximize:
                win32gui.SendMessage(chat_history_window.handle, win32con.WM_SYSCOMMAND, win32con.SC_MAXIMIZE,0)
        return chat_history_window,main_window

    @staticmethod
    def open_chat_history(friend:str,TabItem:Literal['文件','图片与视频','链接','音乐与音频','小程序','视频号','日期','群成员']=None,
        search_pages:int=None,is_maximize:bool=None,close_weixin:bool=None)->WindowSpecification:
        '''
        该方法用于打开好友聊天记录界面
        Args:
            friend:好友备注名称,需提供完整名称
            TabItem:聊天记录界面打开的具体分区{'文件','图片与视频','链接','音乐与音频','小程序','视频号','日期','群成员'}中的任意一个
            search_pages:在会话列表中查询查找好友时滚动列表的次数,默认为5,一次可查询5-12人,当search_pages为0时,直接从顶部搜索栏搜索好友信息打开聊天界面
            is_maximize:微信界面是否全屏,默认不全屏
            close_weixin:任务结束后是否关闭微信,默认关闭
        Returns:
            chat_history_window:聊天记录窗口
        '''
        if is_maximize is None:
            is_maximize=GlobalConfig.is_maximize
        if close_weixin is None:
            close_weixin=GlobalConfig.close_weixin
        if search_pages is None:
            search_pages=GlobalConfig.search_pages
        #增加窗口名称,避免出现打开多个聊天窗口时出现ElementAmbigousError
        ChatHistoryWindow=Independent_window.ChatHistoryWindow
        main_window=Navigator.open_dialog_window(friend=friend,is_maximize=is_maximize,search_pages=search_pages)
        chat_history_button=main_window.child_window(**Buttons.ChatHistoryButton)
        if not chat_history_button.exists(timeout=0.2):
            main_window.close()
            raise NotFriendError(f'非正常好友或群聊！无法打开该好友或群聊的聊天记录界面')
        is_group_chat=Tools.is_group_chat(main_window)
        if not is_group_chat:
            if GlobalConfig.language=='简体中文':
                #4.1.12标题里的“”换成了""
                if version.parse(GlobalConfig.Version)>=version.parse('4.1.12'):
                    title_re=rf'与"{friend}"' 
                else: 
                    title_re=rf'与“{friend}”'
            #微信语言是英文时，为适应所有不同版本的好友聊天记录窗口标题,要分别匹配History大小写的两种情况
            if GlobalConfig.language=='English':title_re=rf'Chat [Hh]istory with "{friend}"'
            if GlobalConfig.language=='繁體中文':title_re=rf'與「{friend}」'
        else:
            if GlobalConfig.language=='简体中文':
                if version.parse(GlobalConfig.Version)>=version.parse('4.1.12'):
                    title_re=rf'"{friend}"的'#4.1.12“”换成了""
                else:
                    title_re=rf'“{friend}”的'#4.1.12“”换成了""
            #微信语言是英文时，为适应所有不同版本的群聊聊天记录窗口标题,要分别匹配四种情况，History大小写，介词是for还是of。早期是for现在是of
            if GlobalConfig.language=='English':title_re=rf'Chat [Hh]istory (for|of) "{friend}"'
            if GlobalConfig.language=='繁體中文':title_re=rf'「{friend}」的'
        ChatHistoryWindow['title_re']=title_re
        ChatHistoryWindow['found_index']=0
        chat_history_button.click_input() 
        chat_history_window=Tools.move_window_to_center(ChatHistoryWindow)
        tab_button=chat_history_window.child_window(control_type='Button',class_name="mmui::XMouseEventView")
        if tab_button.exists(timeout=0.2):
            tab_button.click_input()
        if isinstance(TabItem,str):
            tabItems={'文件':TabItems.FileTabItem,'图片与视频':TabItems.PhotoAndVideoTabItem,'链接':TabItems.LinkTabItem,
            '音乐与音频':TabItems.MusicTabItem,'小程序':TabItems.MiniProgramTabItem,'视频号':TabItems.ChannelTabItem,'日期':TabItems.DateTabItem}
            item=tabItems.get(TabItem)
            if item is not None:chat_history_window.child_window(**item).click_input()    
        if close_weixin:
            main_window.close()
        return chat_history_window

    @staticmethod
    def open_add_friend_panel(is_maximize:bool=None)->tuple[WindowSpecification,WindowSpecification]:
        '''
        该方法用于打开添加好友窗口
        Args:
            is_maximize:微信界面是否全屏,默认不全屏。
        Returns:
            (addfriendWindow,main_window):添加好友窗口,微信主界面
        '''
        if is_maximize is None:
            is_maximize=GlobalConfig.is_maximize
        main_window=Navigator.open_weixin()
        main_window.child_window(**SideBar.Weixin).click_input()
        quick_actions_button=main_window.child_window(**Buttons.QuickActionsButton)
        quick_actions_list=main_window.child_window(**Lists.QuickActionsList)
        quick_actions_button.click_input()
        #快捷操作点击后在弹出的列表内上下滚动选择添加好友选项
        quick_actions_list.type_keys('{UP}'*2)
        quick_actions_list.type_keys('{ENTER}')
        addfriendWindow=Tools.move_window_to_center(Window=Independent_window.AddFriendWindow)
        return addfriendWindow,main_window


    @staticmethod
    def search_official_account(name:str,open:bool=False,seperate:bool=False,load_delay:float=None,subscribe:bool=False,is_maximize:bool=None,close_weixin:bool=None)->tuple[bool|WindowSpecification]:
        '''
        该方法用于搜索指定的微信公众号,根据参数决定是否打开
        Args:
            name:微信公众号名称,必须是全称!
            open:是否打开搜索到的公众号
            seperate:搜一搜窗口是否独立显示
            subscribe:是否关注该公众号(当且仅当有搜索结果且open为True时生效)
            load_delay:加载搜索公众号结果的时间,单位:s
            is_maximize:微信界面是否全屏,默认不全屏
        Returns:
            (search_status,window):搜索结果是否存在和返回的界面,指定open且有搜索结果存在时返回的是打开的公众号主页,否则是搜索结果窗口
        '''
        search_status=False
        if is_maximize is None:
            is_maximize=GlobalConfig.is_maximize
        if load_delay is None:
            load_delay=GlobalConfig.load_delay
        if close_weixin is None:
            close_weixin=GlobalConfig.close_weixin
        Navigator.close_wx_chrome_windows()
        search_window=Navigator.open_search(is_maximize=is_maximize,close_weixin=close_weixin)
        official_acount_button=search_window.child_window(**Buttons.OfficialAcountButton)
        if not official_acount_button.exists(timeout=load_delay,retry_interval=0.1):
            search_window.close()
            print('网络不良,请尝试增加load_delay时长,或更换网络!')
            return 
        official_acount_button.click_input()
        SystemSettings.copy_text_to_clipboard(name)
        pyautogui.hotkey('ctrl','v',interval=0.5)
        pyautogui.press('enter',interval=0.5)
        search_result=search_window.child_window(control_type="Button",found_index=0,framework_id="Chrome",title_re=name)
        if search_result.exists(timeout=load_delay,retry_interval=0.1):search_status=True
        if open and search_status:
            search_result.click_input()
            time.sleep(2)
            if seperate:search_window.close()
            official_acount_window=Tools.move_window_to_center(Window=Independent_window.OfficialAccountWindow)
            subscribe_button=official_acount_window.child_window(**Buttons.SubScribeButton)
            if subscribe_button.exists(timeout=1) and subscribe:subscribe_button.click_input()
            return search_status,official_acount_window
        return search_status,search_window

    @staticmethod
    def search_channels(search_content:str,seperate:bool=False,load_delay:float=None,
        is_maximize:bool=None,close_weixin:bool=None)->WindowSpecification:
        '''
        该方法用于打开视频号并搜索指定内容
        Args:
            search_content:在视频号内待搜索内容
            seperate:视频号窗口是否独立显示
            load_delay:加载查询结果的时间,单位:s
            is_maximize:微信界面是否全屏,默认不全屏。、
        Returns:
            search_result_window:搜索结果窗口
        '''
        if load_delay is None:
            load_delay=GlobalConfig.load_delay
        if is_maximize is None:
            is_maximize=GlobalConfig.is_maximize
        if close_weixin is None:
            close_weixin=GlobalConfig.close_weixin
        Navigator.close_wx_chrome_windows()
        channels_window=Navigator.open_channels(is_maximize=is_maximize,seperate=seperate,close_weixin=close_weixin)
        channels_window.child_window(control_type='Button',title='搜索',framework_id='Chrome').click_input()
        search_bar=channels_window.child_window(control_type='Edit',title='搜索',framework_id='Chrome')
        if search_bar.exists(timeout=load_delay,retry_interval=0.1):
            search_bar.set_text(search_content)
            pyautogui.press('enter')
            time.sleep(2)
            search_result_window=Tools.move_window_to_center(Independent_window.ChannelsWindow)
            return search_result_window
        else:
            channels_window.close()
            print('网络不良,请尝试增加load_delay时长,或更换网络!')
            return None
           
    @staticmethod
    def search_miniprogram(name:str,open:bool=False,seperate:bool=False,load_delay:float=None,is_maximize:bool=None,
        close_weixin:bool=None)->tuple[bool|WindowSpecification]:
        '''
        该方法用于搜索并打开指定小程序
        Args:
            name:微信小程序名字,必须是全称!
            open:是否打开搜索到的小程序
            seperate:小程序面板窗口是否独立显示
            load_delay:搜索小程序名称后等待时长,默认为2秒
            is_maximize:微信界面是否全屏,默认不全屏。
            close_weixin:任务结束后是否关闭微信,默认关闭。
        Returns:
            (search_status,window):搜索结果是否存在和返回的界面,指定open且有搜索结果存在时返回的是打开的小程序主页,否则是搜索结果窗口
        '''
        if load_delay is None:
            load_delay=GlobalConfig.load_delay
        if is_maximize is None:
            is_maximize=GlobalConfig.is_maximize
        if close_weixin is None:
            close_weixin=GlobalConfig.close_weixin
        search_status=False
        Navigator.close_wx_chrome_windows()
        program_window=Navigator.open_miniprogram_pane(is_maximize=is_maximize,close_weixin=close_weixin)
        search_edit=program_window.child_window(control_type='Edit',title='搜索')
        search_edit.set_text(name)
        pyautogui.press("enter",interval=0.5)
        if seperate:desktop.window(class_name='Chrome_WidgetWin_0',found_index=1).close()#关掉小程序窗口
        search_result_window=Tools.move_window_to_center(Independent_window.MiniProgramWindow)#搜索结果的窗口置于屏幕中间
        Tools.cancel_pin(search_result_window)#取消置顶
        container=search_result_window.child_window(control_type="Document",auto_id="RootWebArea")#搜索结果容器
        search_result=container.child_window(title=name,control_type='Text',found_index=0)
        if search_result.exists(timeout=load_delay,retry_interval=0.1):search_status=True
        if open and search_status:
            search_result.click_input()
            search_result_window.close()
            time.sleep(2)
            program=desktop.window(control_type='Window',title=name)
            return search_status,program
        return search_status,search_result_window