# feature_list/src

## Fixed

| 位置 | 修改内容 |
| :--- | :--- |
| \src\pyweixin\WeChatTools.py\Class Navigator open_channels | **适配不同版本的视频号窗口打开方式** |
| \src\pyweixin\WeChatTools.py\Class Navigator open_search | **适配不同版本的搜一搜窗口打开方式** |
| \src\pyweixin\WeChatTools.py\Class Navigator open_miniprogram_panel | **适配不同版本的小程序面板窗口打开方式** |
| \src\pyweixin\WeChatTools.py\Class Navigator search_channels | **适配不同版本的视频号搜索方式** |
| \src\pyweixin\WeChatTools.py\Class Navigator search_miniprogram | **适配不同版本的小程序搜索方式** |
| \src\pyweixin\WeChatTools.py\Class Navigator send_official_account | **适配不同版本的公众号搜索方式** |
| \src\pyweixin\WeChatTools.py\Class Navigator open_chat_history | **适应不同版本聊天记录窗口打开方式** |
| \src\pyweixin\WeChatTools.py\Class Navigator open_friend_moments | **适配好友朋友圈窗口独立显示时的情况** |
| \src\pyweixin\WeChatTools.py\Class Tools where_userlib_folder | **修复拿不到userlib文件夹路径问题** |
| \src\pyweixin\WeChatAuto.py\Class FriendSettings change_remark | **修复无法修改好友备注和描述的问题** |

## Remove

| \src\pyweixin\WeChatAuto.py\Class FriendSettings add_new_friend | **移除添加好友方法(具有风险的方法不做)** |
| \src\pyweixin\WeChatAuto.py\Class FriendSettings delete_friend | **移除删除好友方法(具有风险的方法不做)** |
| \src\pyweixin\WeChatAuto.py\Class Moments post_notes | **新版笔记窗口变化较大,不再支持该方法** |

## ToDo

- 维护内部方法,保证稳定性...
