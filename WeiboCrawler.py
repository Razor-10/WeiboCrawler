import time
import random
import pandas as pd
import datetime
import re
import os
import json
import urllib.parse
import requests
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import NoSuchElementException, TimeoutException, StaleElementReferenceException
from webdriver_manager.chrome import ChromeDriverManager
import jieba
from wordcloud import WordCloud
import matplotlib.pyplot as plt
from collections import Counter
import numpy as np
from PIL import Image
import matplotlib.font_manager as fm

# 设置图表样式
try:
    font_path = 'C:/Windows/Fonts/simhei.ttf'
    font_prop = fm.FontProperties(fname=font_path)
    plt.rcParams['font.family'] = ['SimHei']
    plt.rcParams['axes.unicode_minus'] = False
except:
    print("无法加载中文字体，使用默认字体")

class WeiboKeywordCrawler:
    def __init__(self, base_data_dir="data"):
        self.driver = None
        self.base_data_dir = base_data_dir
        self.setup_driver()
        # 初始化情感词典
        self.setup_sentiment_lexicons()

    def setup_driver(self):
        """配置Chrome驱动"""
        print("正在初始化浏览器驱动...")
        chrome_options = Options()

        # 浏览器配置选项
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')

        # 设置用户代理
        user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ]
        chrome_options.add_argument(f'--user-agent={random.choice(user_agents)}')

        try:
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

            # 设置页面加载超时
            self.driver.set_page_load_timeout(30)
            self.driver.set_script_timeout(30)
            print("浏览器驱动初始化成功")
        except Exception as e:
            print(f"自动下载驱动失败: {e}")
            driver_path = input("请输入ChromeDriver路径: ").strip()
            service = Service(driver_path)
            self.driver = webdriver.Chrome(service=service, options=chrome_options)

    def setup_sentiment_lexicons(self):
        """设置情感词典"""
        # 积极情感词汇
        self.positive_words = {
            '好', '优秀', '棒', '赞', '精彩', '美丽', '漂亮', '喜欢', '爱', '开心', '高兴', '快乐',
            '满意', '舒适', '方便', '快捷', '高效', '先进', '现代', '干净', '整洁', '安静', '和谐',
            '繁荣', '发展', '进步', '提升', '改善', '优化', '创新', '创意', '独特', '特色', '经典',
            '完美', '理想', '优质', '高端', '豪华', '舒适', '温馨', '亲切', '热情', '友好', '专业',
            '负责', '诚信', '可靠', '安全', '稳定', '健康', '环保', '绿色', '可持续', '智能', '智慧',
            '便捷', '省时', '省力', '省钱', '实惠', '划算', '值得', '推荐', '建议', '支持', '鼓励',
            '表扬', '称赞', '夸奖', '感谢', '感激', '感动', '惊喜', '期待', '希望', '信心', '乐观',
            '积极', '向上', '阳光', '正能量', '成功', '成就', '胜利', '突破', '创新', '领先', '一流',
            '顶级', '极致', '卓越', '非凡', '出色', '突出', '显著', '明显', '大幅', '快速', '迅猛',
            '稳定', '持续', '长期', '深远', '重要', '关键', '核心', '主要', '必要', '必须', '应该',
            '应当', '值得', '有意义', '有价值', '有前途', '有希望', '有潜力', '有发展', '有前景'
        }

        # 消极情感词汇
        self.negative_words = {
            '差','避雷', '坏', '糟糕', '烂', '差劲', '难看', '丑陋', '讨厌', '恨', '生气', '愤怒', '不满',
            '失望', '沮丧', '悲伤', '难过', '痛苦', '难受', '不舒服', '不方便', '慢', '低效', '落后',
            '陈旧', '脏', '乱', '吵', '嘈杂', '冲突', '矛盾', '衰退', '倒退', '下降', '降低', '恶化',
            '破坏', '损坏', '故障', '问题', '缺陷', '不足', '缺点', '弱点', '错误', '失误', '失败',
            '损失', '浪费', '昂贵', '贵', '不值', '坑人', '骗人', '虚假', '伪劣', '假冒', '危险',
            '不安全', '不稳定', '不可靠', '不负责', '不专业', '冷淡', '冷漠', '无情', '苛刻', '严格',
            '困难', '艰难', '复杂', '繁琐', '麻烦', '困扰', '烦恼', '焦虑', '担心', '忧虑', '恐惧',
            '害怕', '紧张', '压力', '负担', '累', '疲劳', '疲惫', '困倦', '病', '痛', '伤', '死',
            '失败', '挫折', '打击', '损失', '亏损', '破产', '倒闭', '失业', '贫困', '困难', '艰难',
            '严峻', '严重', '重大', '危机', '危险', '威胁', '挑战', '问题', '难题', '困境', '僵局',
            '停滞', '衰退', '萧条', '低迷', '冷淡', '冷漠', '忽视', '忽略', '遗忘', '放弃', '抛弃',
            '拒绝', '反对', '抵制', '抗议', '抱怨', '投诉', '批评', '指责', '谴责', '抨击', '攻击', '再也不会去'
        }

        print("情感词典初始化完成")
        print(f"积极词汇数量: {len(self.positive_words)}")
        print(f"消极词汇数量: {len(self.negative_words)}")

    def weibo_login(self):
        """微博登录处理 - 修改：提供20秒登录时间，使用更可靠的登录检测"""
        print("正在处理登录...")

        try:
            self.driver.get("https://weibo.com")
            time.sleep(3)

            # 检查是否已经登录 - 通过检查登录后特有的元素
            try:
                # 尝试查找登录后的元素，如用户头像、导航栏等
                logged_in_elements = [
                    (By.CSS_SELECTOR, ".nav_item .name"),  # 用户名称
                    (By.CSS_SELECTOR, ".gn_name"),  # 顶部导航用户名
                    (By.CSS_SELECTOR, ".B_index .name"),  # 首页用户名
                ]

                is_logged_in = False
                for by, selector in logged_in_elements:
                    try:
                        element = self.driver.find_element(by, selector)
                        if element.is_displayed():
                            print("检测到已登录状态")
                            return True
                    except:
                        continue

                # 如果没有找到登录后元素，检查是否有登录表单
                try:
                    login_form = self.driver.find_element(By.CSS_SELECTOR, ".login_form")
                    if login_form.is_displayed():
                        print("需要登录，检测到登录表单")
                        is_logged_in = False
                except:
                    # 没有登录表单，可能已经登录但元素选择器不匹配
                    # 检查页面标题或URL是否有登录相关字样
                    current_title = self.driver.title.lower()
                    current_url = self.driver.current_url.lower()
                    if "login" in current_title or "login" in current_url or "passport" in current_url:
                        is_logged_in = False
                    else:
                        # 如果没有登录相关字样，可能已经登录
                        print("未检测到登录表单，可能已登录")
                        return True

            except Exception as e:
                print(f"检查登录状态时出错: {e}")

            # 如果需要登录，给用户时间手动登录
            print("需要登录，请在浏览器中手动登录...")
            print("你有20秒时间完成登录")

            # 等待手动登录 - 修改：等待20秒
            login_wait_time = 20
            print(f"倒计时开始：")
            for i in range(login_wait_time, 0, -1):
                print(f"\r剩余时间: {i}秒", end="", flush=True)
                time.sleep(1)

            print("\n登录等待时间结束")

            # 再次检查登录状态
            try:
                logged_in_elements = [
                    (By.CSS_SELECTOR, ".nav_item .name"),
                    (By.CSS_SELECTOR, ".gn_name"),
                    (By.CSS_SELECTOR, ".B_index .name"),
                ]

                for by, selector in logged_in_elements:
                    try:
                        element = self.driver.find_element(by, selector)
                        if element.is_displayed():
                            print("登录成功!")
                            return True
                    except:
                        continue

                # 检查页面标题和URL
                current_title = self.driver.title.lower()
                current_url = self.driver.current_url.lower()
                if "login" not in current_title and "login" not in current_url and "passport" not in current_url:
                    print("登录成功!")
                    return True

            except Exception as e:
                print(f"检查登录状态时出错: {e}")

            print("登录超时或失败，继续尝试爬取公开数据...")
            return False

        except Exception as e:
            print(f"登录处理出错: {e}")
            return False

    def build_search_url(self, keyword_group, start_datetime=None, end_datetime=None, page=1):
        """构建微博搜索URL - 支持精确到小时的时间范围"""
        # 将关键词组中的关键词用空格连接
        if isinstance(keyword_group, list):
            search_query = " ".join(keyword_group)
        else:
            search_query = keyword_group

        encoded_keyword = urllib.parse.quote(search_query)

        # 构建时间范围
        if start_datetime and end_datetime:
            # 解析日期时间
            if isinstance(start_datetime, str):
                start_date, start_hour = self.parse_datetime(start_datetime)
                end_date, end_hour = self.parse_datetime(end_datetime)
            else:
                # 假设是datetime对象
                start_date = start_datetime.strftime("%Y-%m-%d")
                start_hour = str(start_datetime.hour)
                end_date = end_datetime.strftime("%Y-%m-%d")
                end_hour = str(end_datetime.hour)
        else:
            # 默认搜索当前小时
            current_time = datetime.datetime.now()
            start_date = current_time.strftime("%Y-%m-%d")
            start_hour = str(current_time.hour)
            end_date = start_date
            end_hour = start_hour

        # 微博搜索URL格式，包含精确到小时的时间范围参数和分页
        search_url = f"https://s.weibo.com/weibo?q={encoded_keyword}&typeall=1&suball=1&timescope=custom:{start_date}-{start_hour}:{end_date}-{end_hour}&Refer=g&page={page}"

        print(f"搜索URL: {search_url}")
        return search_url

    def parse_datetime(self, datetime_str):
        """解析日期时间字符串，返回日期和小时部分"""
        try:
            # 处理格式如 "2023-01-01-12" (年-月-日-小时)
            if '-' in datetime_str and len(datetime_str.split('-')) == 4:
                parts = datetime_str.split('-')
                date_part = f"{parts[0]}-{parts[1]}-{parts[2]}"
                hour_part = parts[3]
                return date_part, hour_part
            # 处理datetime对象
            elif isinstance(datetime_str, datetime.datetime):
                date_part = datetime_str.strftime("%Y-%m-%d")
                hour_part = str(datetime_str.hour)
                return date_part, hour_part
            else:
                # 默认返回当前时间
                current_time = datetime.datetime.now()
                return current_time.strftime("%Y-%m-%d"), str(current_time.hour)
        except Exception as e:
            print(f"解析日期时间失败: {e}, 使用当前时间")
            current_time = datetime.datetime.now()
            return current_time.strftime("%Y-%m-%d"), str(current_time.hour)

    def wait_for_element(self, by, value, timeout=15):
        """等待元素出现的通用方法"""
        try:
            element = WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((by, value))
            )
            return element
        except TimeoutException:
            print(f"等待元素超时: {value}")
            return None

    def search_weibo_by_keyword_group(self, keyword_group, start_datetime=None, end_datetime=None,
                                     max_pages=50, save_path=None):
        """根据关键词组搜索微博 - 支持精确到小时的时间范围，每个小时独立保存"""
        if isinstance(keyword_group, list):
            keyword_str = " + ".join(keyword_group)
        else:
            keyword_str = keyword_group

        # 显示时间范围信息
        time_info = "默认时间范围"
        if start_datetime and end_datetime:
            if isinstance(start_datetime, str):
                time_info = f"{start_datetime} 至 {end_datetime}"
            else:
                time_info = f"{start_datetime.strftime('%Y-%m-%d-%H')} 至 {end_datetime.strftime('%Y-%m-%d-%H')}"

        print(f"正在搜索关键词组: {keyword_str} ({time_info})")

        all_posts = []
        page = 1
        consecutive_empty_pages = 0
        max_consecutive_empty = 3

        while page <= max_pages and consecutive_empty_pages < max_consecutive_empty:
            print(f"正在获取第 {page} 页...")

            try:
                # 构建搜索URL
                search_url = self.build_search_url(keyword_group, start_datetime, end_datetime, page)
                self.driver.get(search_url)

                # 等待页面加载
                print("等待搜索结果加载...")
                time.sleep(3)

                # 检查是否显示"未找到相关结果"
                page_text = self.driver.page_source
                if "未找到相关结果" in page_text or "抱歉，未找到相关微博" in page_text:
                    print(f"第 {page} 页未找到相关结果，连续空页数: {consecutive_empty_pages + 1}")
                    consecutive_empty_pages += 1
                    page += 1

                    # 等待后再尝试下一页
                    delay = random.uniform(0.5, 1.2)
                    time.sleep(delay)
                    continue

                # 等待可能的卡片元素出现
                if not self.wait_for_element(By.CSS_SELECTOR, ".card-wrap", 10):
                    print(f"第 {page} 页未找到微博卡片，可能页面结构变化或搜索结果为空，连续空页数: {consecutive_empty_pages + 1}")
                    consecutive_empty_pages += 1
                    page += 1

                    # 等待后再尝试下一页
                    delay = random.uniform(0.5, 1.2)
                    time.sleep(delay)
                    continue

                # 提取当前页的微博数据
                page_posts = self.extract_all_weibo_posts_from_page()

                # 为每条数据添加搜索关键词和时间信息
                for post in page_posts:
                    post["用于搜索的关键词"] = keyword_str
                    if start_datetime and end_datetime:
                        if isinstance(start_datetime, str):
                            post["搜索开始时间"] = start_datetime
                            post["搜索结束时间"] = end_datetime
                        else:
                            post["搜索开始时间"] = start_datetime.strftime("%Y-%m-%d-%H")
                            post["搜索结束时间"] = end_datetime.strftime("%Y-%m-%d-%H")

                if page_posts:
                    print(f"第 {page} 页找到 {len(page_posts)} 条数据")
                    all_posts.extend(page_posts)
                    consecutive_empty_pages = 0  # 重置连续空页计数

                    print(f"当前累计数据量: {len(all_posts)} 条")
                else:
                    print(f"第 {page} 页没有找到数据，连续空页数: {consecutive_empty_pages + 1}")
                    consecutive_empty_pages += 1

                # 检查是否有下一页
                if not self.has_next_page():
                    print("没有下一页，停止搜索")
                    break

                # 如果连续空页数达到最大值，停止搜索
                if consecutive_empty_pages >= max_consecutive_empty:
                    print(f"连续 {max_consecutive_empty} 页未找到相关结果，停止搜索")
                    break

                page += 1

                # 页面间延迟
                delay = random.uniform(0.5, 3)
                print(f"等待 {delay:.1f} 秒后获取下一页...")
                time.sleep(delay)

            except Exception as e:
                print(f"获取第 {page} 页时出错: {e}，连续空页数: {consecutive_empty_pages + 1}")
                consecutive_empty_pages += 1
                page += 1
                continue

        # 打印搜索总结
        if consecutive_empty_pages >= max_consecutive_empty:
            print(f"搜索停止原因: 连续 {max_consecutive_empty} 页未找到相关结果")
        elif page > max_pages:
            print(f"搜索停止原因: 已达到最大页数限制 ({max_pages} 页)")
        else:
            print("搜索停止原因: 没有更多页面")

        # 保存当前小时的数据到指定路径
        if save_path and all_posts:
            self.save_hourly_data(all_posts, save_path, keyword_str, start_datetime, end_datetime)

        return all_posts

    def save_hourly_data(self, data, save_path, keyword_str, start_datetime, end_datetime):
        """保存当前小时的数据到CSV文件"""
        if not data:
            print(f"没有数据可保存到 {save_path}")
            return

        try:
            # 确保目录存在
            os.makedirs(os.path.dirname(save_path), exist_ok=True)

            # 创建DataFrame
            df = pd.DataFrame(data)

            # 去重
            initial_count = len(df)
            df = df.drop_duplicates(subset=['微博ID', '用户昵称', '发布时间', '微博内容'], keep='first')
            final_count = len(df)

            # 保存到CSV
            df.to_csv(save_path, index=False, encoding='utf_8_sig')

            print(f"✓ 数据已保存到: {save_path}")
            print(f"  去重前: {initial_count} 条")
            print(f"  去重后: {final_count} 条")

            # 统计坐标数据
            coord_count = len(df[(df['经度'] != '') & (df['纬度'] != '')])
            location_count = len(df[df['位置名称'] != ''])
            print(f"  包含位置名称: {location_count} 条")
            print(f"  包含经纬度坐标: {coord_count} 条")

        except Exception as e:
            print(f"保存数据到 {save_path} 时出错: {e}")

    def has_next_page(self):
        """检查是否有下一页"""
        try:
            next_selectors = [
                ".next",
                "a.next",
                ".page-next",
                "a[class*='next']"
            ]

            for selector in next_selectors:
                next_buttons = self.driver.find_elements(By.CSS_SELECTOR, selector)
                for button in next_buttons:
                    if button.is_displayed() and button.is_enabled():
                        return True

            # 检查页码按钮
            page_buttons = self.driver.find_elements(By.CSS_SELECTOR, "a[href*='page=']")
            for button in page_buttons:
                if button.is_displayed() and "下一页" in button.text:
                    return True

            return False
        except:
            return False

    def extract_all_weibo_posts_from_page(self):
        """从当前页面提取所有微博帖子数据"""
        print("正在提取微博帖子数据...")
        posts = []

        try:
            # 使用多种选择器尝试查找微博卡片
            card_selectors = [
                ".card-wrap",
                ".card",
                "[node-type='feed']",
                ".WB_cardwrap",
                ".wbcard"
            ]

            cards = []
            for selector in card_selectors:
                found_cards = self.driver.find_elements(By.CSS_SELECTOR, selector)
                if found_cards:
                    print(f"使用选择器 '{selector}' 找到 {len(found_cards)} 个微博卡片")
                    cards.extend(found_cards)

            if not cards:
                print("未找到任何微博卡片，尝试通用选择器")
                all_divs = self.driver.find_elements(By.CSS_SELECTOR, "div")
                cards = [card for card in all_divs if any(cls in card.get_attribute("class") for cls in ["card", "feed", "wbcard"])]
                print(f"通过通用选择器找到 {len(cards)} 个可能卡片")

            # 处理所有卡片
            valid_card_count = 0
            for card in cards:
                try:
                    post_data = self.parse_single_post(card)
                    if post_data:
                        posts.append(post_data)
                        valid_card_count += 1
                        if valid_card_count % 10 == 0:
                            print(f"已解析 {valid_card_count} 条有效微博数据")
                except Exception as e:
                    print(f"解析卡片失败: {e}")
                    continue

            print(f"本页成功解析 {valid_card_count} 条微博数据")

        except Exception as e:
            print(f"提取帖子数据时出错: {e}")

        return posts

    def parse_single_post(self, card):
        """解析单条微博帖子 - 增强错误处理，改进坐标提取"""
        max_retries = 3
        for attempt in range(max_retries):
            try:
                # 获取用户信息
                user_name = self.extract_user_info(card)

                # 获取微博内容
                content = self.extract_content(card)

                # 获取发布时间
                publish_time = self.extract_publish_time(card)
                publish_time = self.trans_time(publish_time)

                # 获取互动数据
                reposts, comments, likes = self.extract_interaction_data(card)

                # 获取微博ID和链接
                weibo_id, post_link = self.extract_weibo_info(card)

                # 提取位置信息和坐标 - 增强版
                location_info = self.enhanced_extract_location_info(card, content)

                # 如果基本数据都没有，可能是无效卡片
                if not user_name and not content:
                    return None

                post_data = {
                    "微博ID": weibo_id,
                    "微博链接": post_link,
                    "用户昵称": user_name,
                    "发布时间": publish_time,
                    "微博内容": content,
                    "转发数": reposts,
                    "评论数": comments,
                    "点赞数": likes,
                    "位置名称": location_info.get("location_name", ""),
                    "经度": location_info.get("longitude", ""),
                    "纬度": location_info.get("latitude", ""),
                    "位置详情": location_info.get("location_detail", ""),
                    "位置来源": location_info.get("source", ""),
                    "采集时间": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "用于搜索的关键词": ""  # 先留空，将在外部填充
                }

                # 如果有位置信息，特别显示
                if location_info.get("location_name") or location_info.get("longitude"):
                    print(f"✓ 找到位置信息: {location_info.get('location_name')} - 坐标: {location_info.get('longitude')}, {location_info.get('latitude')}")

                return post_data

            except StaleElementReferenceException:
                if attempt < max_retries - 1:
                    print("元素状态过期，重试中...")
                    time.sleep(1)
                    continue
                else:
                    print("元素状态过期，重试次数用尽")
                    return None
            except Exception as e:
                print(f"解析单条微博失败: {e}")
                return None

        return None

    def extract_user_info(self, card):
        """提取用户信息"""
        user_selectors = [
            ".name",
            ".username",
            ".nickname",
            "[node-type='name']",
            ".WB_author",
            "a.nk",
            ".txt_attr"
        ]

        for selector in user_selectors:
            try:
                user_element = card.find_element(By.CSS_SELECTOR, selector)
                user_name = user_element.text.strip()
                if user_name:
                    return user_name
            except NoSuchElementException:
                continue

        # 最后尝试通过链接获取
        try:
            user_links = card.find_elements(By.CSS_SELECTOR, "a")
            for link in user_links:
                if link.text.strip() and len(link.text.strip()) < 20:
                    user_name = link.text.strip()
                    return user_name
        except:
            pass

        return ""

    def extract_content(self, card):
        """提取微博内容"""
        content_selectors = [
            "p[node-type='feed_list_content']",
            ".weibo-text",
            ".WB_text",
            ".content",
            ".txt"
        ]

        for selector in content_selectors:
            try:
                content_element = card.find_element(By.CSS_SELECTOR, selector)
                content = content_element.text.strip()
                if content:
                    return content
            except NoSuchElementException:
                continue
        return ""

    def extract_publish_time(self, card):
        """提取发布时间"""
        time_selectors = [
            "a[node-type='feed_list_item_date']",
            ".time",
            ".date",
            ".WB_time",
            ".from"
        ]

        for selector in time_selectors:
            try:
                time_element = card.find_element(By.CSS_SELECTOR, selector)
                publish_time = time_element.get_attribute("title") or time_element.text.strip()
                if publish_time:
                    return publish_time
            except NoSuchElementException:
                continue
        return ""

    def extract_interaction_data(self, card):
        """提取互动数据"""
        action_selectors = [
            ".card-act",
            ".feed_action",
            ".WB_feed_handle",
            ".toolbar"
        ]

        reposts = comments = likes = 0
        for selector in action_selectors:
            try:
                action_elements = card.find_elements(By.CSS_SELECTOR, f"{selector} li")
                if action_elements:
                    actions = [elem.text for elem in action_elements]
                    reposts = self.extract_count(actions[1] if len(actions) > 1 else "")
                    comments = self.extract_count(actions[2] if len(actions) > 2 else "");
                    likes = self.extract_count(actions[3] if len(actions) > 3 else "")
                    break
            except:
                continue

        return reposts, comments, likes

    def extract_weibo_info(self, card):
        """提取微博ID和链接"""
        try:
            post_link = ""
            link_elements = card.find_elements(By.CSS_SELECTOR, "a")
            for link in link_elements:
                href = link.get_attribute("href")
                if href and "weibo.com" in href and "status" in href:
                    post_link = href
                    break
            weibo_id = self.extract_weibo_id(post_link)
            return weibo_id, post_link
        except:
            return "", ""

    def enhanced_extract_location_info(self, card, content):
        """增强版位置信息提取 - 多种策略获取经纬度"""
        location_info = {
            "location_name": "",
            "longitude": "",
            "latitude": "",
            "location_detail": "",
            "source": ""
        }

        try:
            # 策略1: 从位置元素提取
            location_element, location_text = self.extract_location_element(card)
            if location_text:
                location_info["location_name"] = location_text
                location_info["source"] = "位置元素"

            # 策略2: 从链接中提取坐标
            if not location_info.get("longitude"):
                coords_from_links = self.extract_coords_from_links(card)
                if coords_from_links:
                    location_info.update(coords_from_links)
                    location_info["source"] = "链接参数"

            # 策略3: 从内容中提取坐标
            if not location_info.get("longitude") and content:
                coords_from_content = self.extract_coords_from_content(content)
                if coords_from_content:
                    location_info.update(coords_from_content)
                    location_info["source"] = "内容解析"

            # 策略4: 尝试点击位置元素获取详细信息
            if location_element and not location_info.get("longitude"):
                coords_from_click = self.extract_coords_by_clicking(location_element)
                if coords_from_click:
                    location_info.update(coords_from_click)
                    location_info["source"] = "点击位置"

            # 策略5: 从微博API获取POI信息
            if location_info["location_name"] and not location_info.get("longitude"):
                coords_from_api = self.try_get_coords_from_api(location_info["location_name"])
                if coords_from_api:
                    location_info.update(coords_from_api)
                    location_info["source"] = "API查询"

        except Exception as e:
            print(f"提取位置信息时出错: {e}")

        return location_info

    def extract_location_element(self, card):
        """提取位置元素"""
        location_selectors = [
            ".location",
            ".place",
            ".loc",
            "[node-type='feed_list_location']",
            ".WB_location",
            "[title*='位置']",
            ".ficon_location"
        ]

        for selector in location_selectors:
            try:
                location_element = card.find_element(By.CSS_SELECTOR, selector)
                location_text = location_element.text.strip()
                if location_text:
                    return location_element, location_text
            except NoSuchElementException:
                continue
        return None, ""

    def extract_coords_from_links(self, card):
        """从链接中提取坐标"""
        try:
            all_links = card.find_elements(By.CSS_SELECTOR, "a")
            for link in all_links:
                href = link.get_attribute("href")
                if href:
                    # 检查URL中的坐标参数
                    coord_patterns = [
                        r'[?&](?:longitude|lon|lng)=([-.\d]+).*?(?:latitude|lat)=([-.\d]+)',
                        r'[?&](?:latitude|lat)=([-.\d]+).*?(?:longitude|lon|lng)=([-.\d]+)',
                        r'/(\d+\.\d+),(\d+\.\d+)/',
                        r'pois=([-.\d]+),([-.\d]+)'
                    ]

                    for pattern in coord_patterns:
                        coord_match = re.search(pattern, href)
                        if coord_match:
                            return {
                                "longitude": coord_match.group(1),
                                "latitude": coord_match.group(2),
                                "location_detail": href
                            }
        except:
            pass
        return {}

    def extract_coords_from_content(self, content):
        """从内容中提取坐标"""
        coord_patterns = [
            r'(\d+\.\d+)[,\s]+(\d+\.\d+)',  # 39.9042, 116.4074
            r'纬度[:：]\s*(\d+\.\d+)[,\s]+经度[:：]\s*(\d+\.\d+)',  # 纬度: 39.9042, 经度: 116.4074
            r'lat[:：]\s*(\d+\.\d+)[,\s]+lng[:：]\s*(\d+\.\d+)',  # lat: 39.9042, lng: 116.4074
            r'坐标[:：]\s*(\d+\.\d+)[,\s]+(\d+\.\d+)',  # 坐标: 39.9042, 116.4074
            r'[经纬]度[:：]\s*(\d+\.\d+)'  # 经度: 116.4074 纬度: 39.9042
        ]

        for pattern in coord_patterns:
            coord_match = re.search(pattern, content)
            if coord_match:
                groups = coord_match.groups()
                if len(groups) >= 2:
                    return {
                        "longitude": groups[1] if '经' in pattern or 'lng' in pattern else groups[0],
                        "latitude": groups[0] if '经' in pattern or 'lng' in pattern else groups[1]
                    }
        return {}

    def extract_coords_by_clicking(self, location_element):
        """通过点击位置元素获取坐标"""
        try:
            original_window = self.driver.current_window_handle

            # 点击位置元素
            self.driver.execute_script("arguments[0].click();", location_element)
            time.sleep(3)

            # 切换到新窗口
            for window_handle in self.driver.window_handles:
                if window_handle != original_window:
                    self.driver.switch_to.window(window_handle)

                    # 获取新页面的URL
                    new_url = self.driver.current_url

                    # 从URL中提取坐标
                    coord_patterns = [
                        r'[?&](?:longitude|lon|lng)=([-.\d]+).*?(?:latitude|lat)=([-.\d]+)',
                        r'[?&](?:latitude|lat)=([-.\d]+).*?(?:longitude|lon|lng)=([-.\d]+)',
                        r'/(\d+\.\d+),(\d+\.\d+)/'
                    ]

                    result = {}
                    for pattern in coord_patterns:
                        coord_match = re.search(pattern, new_url)
                        if coord_match:
                            result = {
                                "longitude": coord_match.group(1),
                                "latitude": coord_match.group(2),
                                "location_detail": new_url
                            }
                            break

                    # 关闭新窗口并切换回原窗口
                    self.driver.close()
                    self.driver.switch_to.window(original_window)

                    return result

        except Exception as e:
            print(f"点击位置元素时出错: {e}")
            # 确保切换回原窗口
            try:
                self.driver.switch_to.window(self.driver.window_handles[0])
            except:
                pass

        return {}

    def try_get_coords_from_api(self, location_name):
        """尝试通过API获取坐标（需要AppKey）"""
        # 这里可以集成微博开放平台的地理编码API
        # 但由于需要AppKey，这里只提供框架
        # 实际使用时需要申请AppKey并配置
        return {}

    def extract_weibo_id(self, url):
        """从微博URL提取ID"""
        if not url:
            return ""
        try:
            patterns = [
                r'weibo\.com/\d+/([a-zA-Z0-9]+)',
                r'status/(\w+)',
                r'weibo\.com/([a-zA-Z0-9]+)'
            ]
            for pattern in patterns:
                match = re.search(pattern, url)
                if match:
                    return match.group(1)
        except:
            pass
        return ""

    def extract_count(self, text):
        """从文本中提取数字"""
        try:
            if not text:
                return 0
            numbers = re.findall(r'[\d.]+', text)
            if numbers:
                number = float(numbers[0])
                if '万' in text:
                    number *= 10000
                return int(number)
        except:
            pass
        return 0

    def trans_time(self, time_str):
        """转换微博时间格式"""
        try:
            if not time_str:
                return ""

            original_time = time_str

            if re.match(r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}', time_str):
                return time_str

            if '年' in time_str and '月' in time_str and '日' in time_str:
                date_match = re.search(r'(\d{4})年(\d{1,2})月(\d{1,2})日', time_str)
                if date_match:
                    year, month, day = date_match.groups()
                    time_match = re.search(r'(\d{1,2}):(\d{1,2})', time_str)
                    if time_match:
                        hour, minute = time_match.groups()
                        return f"{year}-{month.zfill(2)}-{day.zfill(2)} {hour.zfill(2)}:{minute.zfill(2)}:00"
                    else:
                        return f"{year}-{month.zfill(2)}-{day.zfill(2)} 00:00:00"

            if '/' in time_str and ':' in time_str:
                parts = time_str.split(' ')
                if len(parts) >= 2:
                    date_parts = parts[0].split('/')
                    if len(date_parts) == 3:
                        year, month, day = date_parts
                        time_parts = parts[1].split(':')
                        if len(time_parts) >= 2:
                            hour, minute = time_parts[0], time_parts[1]
                            second = time_parts[2] if len(time_parts) > 2 else "00"
                            return f"{year}-{month.zfill(2)}-{day.zfill(2)} {hour.zfill(2)}:{minute.zfill(2)}:{second.zfill(2)}"

            if '今天' in time_str or '分钟前' in time_str or '小时前' in time_str:
                return time_str

            return original_time

        except Exception as e:
            print(f"时间转换失败: {time_str}, 错误: {e}")
            return time_str

    def crawl_by_hour(self, keyword_groups, year=2023, max_pages_per_group=50):
        """按小时爬取数据 - 针对指定年份的每个小时进行搜索"""
        print(f"开始按小时爬取 {year} 年数据")

        # 创建基础数据目录
        base_dir = os.path.join(self.base_data_dir, str(year))
        os.makedirs(base_dir, exist_ok=True)

        all_hourly_data = []

        # 遍历2023年的每一天
        start_date = datetime.datetime(year, 12, 28)
        end_date = datetime.datetime(year, 12, 31)
        current_date = start_date

        total_hours = 24 * 365
        processed_hours = 0

        while current_date <= end_date:
            # 创建当天目录
            day_dir = os.path.join(base_dir, current_date.strftime("%Y-%m-%d"))
            os.makedirs(day_dir, exist_ok=True)

            # 遍历当天的每个小时
            for hour in range(24):
                processed_hours += 1
                print(f"\n{'='*60}")
                print(f"正在处理 {current_date.strftime('%Y-%m-%d')} {hour:02d}:00")
                print(f"进度: {processed_hours}/{total_hours} 小时 ({processed_hours/total_hours*100:.1f}%)")
                print(f"{'='*60}")

                # 设置时间范围（精确到小时）
                start_datetime = datetime.datetime(year, current_date.month, current_date.day, hour)
                # 修正：将结束时间设为下一小时，例如 00:00 ~ 01:00
                end_datetime = start_datetime + datetime.timedelta(hours=1)

                # 为当前小时创建文件名
                hour_filename = f"weibo_{current_date.strftime('%Y-%m-%d')}_{hour:02d}.csv"
                hour_filepath = os.path.join(day_dir, hour_filename)

                # 检查是否已存在该小时的文件
                if os.path.exists(hour_filepath):
                    print(f"文件已存在: {hour_filepath}")
                    try:
                        # 读取现有文件内容
                        existing_df = pd.read_csv(hour_filepath, encoding='utf_8_sig')
                        existing_count = len(existing_df)
                        print(f"  现有数据: {existing_count} 条")
                        all_hourly_data.extend(existing_df.to_dict('records'))
                    except:
                        print(f"  读取现有文件失败，重新爬取")
                else:
                    # 爬取当前小时的数据
                    hour_data = []

                    for i, keyword_group in enumerate(keyword_groups):
                        print(f"\n处理关键词组 {i+1}/{len(keyword_groups)}: {keyword_group}")

                        try:
                            # 搜索当前小时的数据
                            group_posts = self.search_weibo_by_keyword_group(
                                keyword_group,
                                start_datetime=start_datetime,
                                end_datetime=end_datetime,
                                max_pages=max_pages_per_group,
                                save_path=hour_filepath  # 每个关键词组都会保存到同一文件
                            )

                            hour_data.extend(group_posts)

                            # 关键词组间延迟
                            if i < len(keyword_groups) - 1:
                                delay = random.uniform(0.6, 1.8)
                                print(f"等待 {delay:.1f} 秒后处理下一个关键词组...")
                                time.sleep(delay)

                        except Exception as e:
                            print(f"处理关键词组 {keyword_group} 时出错: {e}")
                            continue

                    # 保存当前小时的数据（如果还没有保存）
                    if hour_data and not os.path.exists(hour_filepath):
                        self.save_hourly_data(hour_data, hour_filepath,
                                            f"all_keywords_{current_date.strftime('%Y-%m-%d')}_{hour:02d}",
                                            start_datetime, end_datetime)

                    all_hourly_data.extend(hour_data)

                # 小时间延迟（避免请求过于频繁）
                delay = random.uniform(0.8, 2)
                print(f"等待 {delay:.1f} 秒后处理下一个小时...")
                time.sleep(delay)

            # 移动到下一天
            current_date += datetime.timedelta(days=1)

        print(f"\n按小时爬取完成！总共处理了 {processed_hours} 个小时")

        # 合并所有数据并生成汇总文件
        self.generate_summary_files(all_hourly_data, keyword_groups, year)

        return all_hourly_data

    def generate_summary_files(self, all_data, keyword_groups, year):
        """生成汇总文件"""
        if not all_data:
            print("没有数据可生成汇总文件")
            return

        print("\n正在生成汇总文件...")

        # 创建汇总目录
        summary_dir = os.path.join(self.base_data_dir, "summary")
        os.makedirs(summary_dir, exist_ok=True)

        # 创建总体DataFrame
        all_df = pd.DataFrame(all_data)

        # 去重
        initial_count = len(all_df)
        all_df = all_df.drop_duplicates(subset=['微博ID', '用户昵称', '发布时间', '微博内容'], keep='first')
        final_count = len(all_df)

        # 按时间排序
        try:
            all_df['发布时间'] = pd.to_datetime(all_df['发布时间'], errors='coerce')
            all_df = all_df.sort_values('发布时间', ascending=False)
            all_df['发布时间'] = all_df['发布时间'].dt.strftime('%Y-%m-%d %H:%M:%S')
        except:
            print("时间排序失败，保持原顺序")

        # 保存总体数据
        overall_file = os.path.join(summary_dir, f"weibo_{year}_all_data.csv")
        all_df.to_csv(overall_file, index=False, encoding='utf_8_sig')
        print(f"总体数据已保存到: {overall_file}")
        print(f"  去重前: {initial_count} 条")
        print(f"  去重后: {final_count} 条")

        # 统计坐标数据
        coord_count = len(all_df[(all_df['经度'] != '') & (all_df['纬度'] != '')])
        location_count = len(all_df[all_df['位置名称'] != ''])
        print(f"  包含位置名称: {location_count} 条")
        print(f"  包含经纬度坐标: {coord_count} 条")

        # 生成每日统计
        daily_stats = []
        if '发布时间' in all_df.columns:
            # 提取日期部分
            all_df['日期'] = all_df['发布时间'].apply(lambda x: x.split(' ')[0] if isinstance(x, str) and ' ' in x else '')

            # 按日期统计
            date_counts = all_df['日期'].value_counts().sort_index()

            for date_str, count in date_counts.items():
                if date_str:
                    daily_stats.append({
                        '日期': date_str,
                        '微博数量': count,
                        '有位置信息的微博': len(all_df[(all_df['日期'] == date_str) & (all_df['位置名称'] != '')]),
                        '有坐标的微博': len(all_df[(all_df['日期'] == date_str) & (all_df['经度'] != '') & (all_df['纬度'] != '')])
                    })

            # 保存每日统计
            daily_stats_file = os.path.join(summary_dir, f"weibo_{year}_daily_stats.csv")
            daily_df = pd.DataFrame(daily_stats)
            daily_df.to_csv(daily_stats_file, index=False, encoding='utf_8_sig')
            print(f"每日统计已保存到: {daily_stats_file}")

        # 生成关键词组统计
        keyword_stats = []
        for i, keyword_group in enumerate(keyword_groups):
            if isinstance(keyword_group, list):
                keyword_str = " + ".join(keyword_group)
            else:
                keyword_str = keyword_group

            # 统计该关键词组的数据
            if '用于搜索的关键词' in all_df.columns:
                count = len(all_df[all_df['用于搜索的关键词'] == keyword_str])
                keyword_stats.append({
                    '关键词组': keyword_str,
                    '微博数量': count,
                    '占比': f"{count/final_count*100:.2f}%" if final_count > 0 else "0%"
                })

        # 保存关键词组统计
        keyword_stats_file = os.path.join(summary_dir, f"weibo_{year}_keyword_stats.csv")
        keyword_df = pd.DataFrame(keyword_stats)
        keyword_df.to_csv(keyword_stats_file, index=False, encoding='utf_8_sig')
        print(f"关键词组统计已保存到: {keyword_stats_file}")

        # 生成汇总Excel
        self.generate_summary_excel(all_data, keyword_groups, [year],
                                   os.path.join(summary_dir, f"weibo_{year}_summary.xlsx"))

        print(f"所有汇总文件已保存到: {summary_dir}")

    def generate_summary_excel(self, data, keyword_groups, years, filename=None):
        """生成汇总Excel表 - 包含关键词组合、年份、命中次数"""
        if not data or not keyword_groups or not years:
            print("缺少必要数据，无法生成汇总表")
            return None

        # 创建汇总数据
        summary_data = []

        # 对每个关键词组和年份组合进行统计
        for keyword_group in keyword_groups:
            if isinstance(keyword_group, list):
                keyword_str = " + ".join(keyword_group)
            else:
                keyword_str = keyword_group

            for year in years:
                # 统计该关键词组在该年份的命中次数
                count = 0
                for post in data:
                    content = post.get('微博内容', '')
                    publish_time = post.get('发布时间', '')

                    # 检查是否包含所有关键词且在指定年份
                    if (all(keyword in content for keyword in (keyword_group if isinstance(keyword_group, list) else [keyword_group])) and
                        str(year) in str(publish_time)):
                        count += 1

                summary_data.append({
                    '关键词组合': keyword_str,
                    '年份': year,
                    '命中次数': count
                })

        # 创建DataFrame
        summary_df = pd.DataFrame(summary_data)

        # 按年份和命中次数排序
        summary_df = summary_df.sort_values(['年份', '命中次数'], ascending=[True, False])

        if not filename:
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            if len(years) == 1:
                time_str = f"{years[0]}年"
            else:
                time_str = f"{min(years)}-{max(years)}年"
            filename = f"微博关键词搜索汇总_{time_str}_{timestamp}.xlsx"

        # 保存为Excel文件
        try:
            # 尝试使用openpyxl引擎
            summary_df.to_excel(filename, index=False, engine='openpyxl')
        except Exception as e:
            print(f"使用openpyxl引擎失败: {e}")
            try:
                # 尝试使用默认引擎
                summary_df.to_excel(filename, index=False)
            except Exception as e2:
                print(f"保存Excel文件失败: {e2}")
                return None

        # 打印汇总统计
        print(f"\n汇总统计表:")
        print(f"  关键词组数量: {len(keyword_groups)}")
        print(f"  年份范围: {min(years)}-{max(years)}")
        print(f"  总组合数: {len(summary_data)}")

        # 显示命中次数最多的组合
        max_hit = summary_df['命中次数'].max()
        top_combinations = summary_df[summary_df['命中次数'] == max_hit]
        if not top_combinations.empty:
            print(f"  最高命中次数: {max_hit}")
            for _, row in top_combinations.iterrows():
                print(f"    最高命中组合: '{row['关键词组合']}' ({row['年份']}年)")

        print(f"汇总表已保存到: {filename}")

        return filename

    def analyze_sentiment_and_generate_wordclouds(self, data, years):
        """分析情感并生成词云图"""
        if not data or not years:
            print("缺少数据，无法进行情感分析和词云图生成")
            return

        print("\n开始情感分析和词云图生成...")

        # 按年份分组数据
        year_data = {}
        for year in years:
            year_posts = [post for post in data if str(year) in post.get('发布时间', '')]
            year_data[year] = year_posts
            print(f"  {year}年: {len(year_posts)}条数据")

        # 为每个年份生成情感分析和词云图
        sentiment_results = {}

        for year, posts in year_data.items():
            if not posts:
                print(f"  {year}年无数据，跳过")
                continue

            print(f"\n正在处理 {year} 年的情感分析...")

            # 提取所有文本内容
            all_text = ' '.join([post.get('微博内容', '') for post in posts])

            if not all_text.strip():
                print(f"  {year}年无有效文本内容，跳过")
                continue

            # 中文分词
            words = jieba.cut(all_text)
            word_list = [word for word in words if len(word) > 1 and not word.isspace()]

            # 统计词频
            word_freq = Counter(word_list)

            # 情感分析
            positive_words_found = []
            negative_words_found = []

            for word, freq in word_freq.items():
                if word in self.positive_words:
                    positive_words_found.append((word, freq))
                elif word in self.negative_words:
                    negative_words_found.append((word, freq))

            # 按词频排序
            positive_words_found.sort(key=lambda x: x[1], reverse=True)
            negative_words_found.sort(key=lambda x: x[1], reverse=True)

            # 计算情感比例
            total_sentiment_words = len(positive_words_found) + len(negative_words_found)
            if total_sentiment_words > 0:
                positive_ratio = len(positive_words_found) / total_sentiment_words
                negative_ratio = len(negative_words_found) / total_sentiment_words
            else:
                positive_ratio = 0
                negative_ratio = 0

            sentiment_results[year] = {
                'positive_words': positive_words_found[:20],  # 取前20个
                'negative_words': negative_words_found[:20],  # 取前20个
                'positive_ratio': positive_ratio,
                'negative_ratio': negative_ratio,
                'total_sentiment_words': total_sentiment_words
            }

            # 打印情感分析结果
            print(f"  {year}年情感分析结果:")
            print(f"    积极词汇数量: {len(positive_words_found)}")
            print(f"    消极词汇数量: {len(negative_words_found)}")
            print(f"    积极比例: {positive_ratio:.2%}")
            print(f"    消极比例: {negative_ratio:.2%}")

            if positive_words_found:
                print(f"    高频积极词汇: {', '.join([f'{word}({freq})' for word, freq in positive_words_found[:10]])}")
            if negative_words_found:
                print(f"    高频消极词汇: {', '.join([f'{word}({freq})' for word, freq in negative_words_found[:10]])}")

            # 生成词云图
            self.generate_wordclouds_for_year(year, positive_words_found, negative_words_found, word_freq)

        # 生成情感比例汇总图
        self.generate_sentiment_summary_chart(sentiment_results, years)

        return sentiment_results

    def generate_wordclouds_for_year(self, year, positive_words, negative_words, all_words_freq):
        """为特定年份生成词云图"""
        try:
            # 创建输出目录
            output_dir = f"wordclouds_{year}"
            os.makedirs(output_dir, exist_ok=True)

            # 生成积极词汇词云
            if positive_words:
                positive_text = ' '.join([word for word, freq in positive_words for _ in range(freq)])
                self.create_wordcloud(positive_text, f"{output_dir}/positive_wordcloud_{year}.png", "积极词汇词云图", 'Greens')

            # 生成消极词汇词云
            if negative_words:
                negative_text = ' '.join([word for word, freq in negative_words for _ in range(freq)])
                self.create_wordcloud(negative_text, f"{output_dir}/negative_wordcloud_{year}.png", "消极词汇词云图", 'Reds')

            # 生成总体词汇词云（排除情感词汇）
            neutral_words = {word: freq for word, freq in all_words_freq.items()
                           if word not in self.positive_words and word not in self.negative_words}
            if neutral_words:
                # 取前100个中性词汇
                top_neutral = dict(sorted(neutral_words.items(), key=lambda x: x[1], reverse=True)[:100])
                neutral_text = ' '.join([word for word, freq in top_neutral.items() for _ in range(freq)])
                self.create_wordcloud(neutral_text, f"{output_dir}/neutral_wordcloud_{year}.png", "中性词汇词云图", 'Blues')

            print(f"  {year}年词云图已保存到 {output_dir} 目录")

        except Exception as e:
            print(f"生成 {year}年词云图时出错: {e}")

    def create_wordcloud(self, text, filename, title, colormap):
        """创建词云图"""
        if not text.strip():
            return

        try:
            # 设置中文字体（需要根据系统调整路径）
            font_path = 'simhei.ttf'  # 或者使用系统中文字体路径

            # 创建词云
            wordcloud = WordCloud(
                font_path=font_path,
                width=800,
                height=600,
                background_color='white',
                colormap=colormap,
                max_words=100,
                relative_scaling=0.5
            ).generate(text)

            # 绘制词云图
            plt.figure(figsize=(10, 8))
            plt.imshow(wordcloud, interpolation='bilinear')
            plt.title(title, fontsize=16, fontweight='bold')
            plt.axis('off')
            plt.tight_layout()

            # 保存图片
            plt.savefig(filename, dpi=300, bbox_inches='tight')
            plt.close()

        except Exception as e:
            print(f"创建词云图失败: {e}")
            # 尝试使用默认字体
            try:
                wordcloud = WordCloud(
                    width=800,
                    height=600,
                    background_color='white',
                    colormap=colormap,
                    max_words=100
                ).generate(text)

                plt.figure(figsize=(10, 8))
                plt.imshow(wordcloud, interpolation='bilinear')
                plt.title(title, fontsize=16, fontweight='bold')
                plt.axis('off')
                plt.tight_layout()
                plt.savefig(filename, dpi=300, bbox_inches='tight')
                plt.close()
            except Exception as e2:
                print(f"使用默认字体创建词云图也失败: {e2}")

    def generate_sentiment_summary_chart(self, sentiment_results, years):
        """生成情感比例汇总图表"""
        if not sentiment_results:
            return

        try:
            # 准备数据
            years_list = []
            positive_ratios = []
            negative_ratios = []

            for year in years:
                if year in sentiment_results:
                    years_list.append(str(year))
                    positive_ratios.append(sentiment_results[year]['positive_ratio'])
                    negative_ratios.append(sentiment_results[year]['negative_ratio'])

            if not years_list:
                return

            # 创建图表
            plt.figure(figsize=(12, 8))

            x = range(len(years_list))
            width = 0.35

            plt.bar(x, positive_ratios, width, label='积极比例', color='lightgreen', alpha=0.8)
            plt.bar(x, negative_ratios, width, bottom=positive_ratios, label='消极比例', color='lightcoral', alpha=0.8)

            plt.xlabel('年份', fontsize=12)
            plt.ylabel('情感比例', fontsize=12)
            plt.title('各年份情感比例分布', fontsize=16, fontweight='bold')
            plt.xticks(x, years_list)
            plt.legend()

            # 在柱状图上添加数值标签
            for i, (pos, neg) in enumerate(zip(positive_ratios, negative_ratios)):
                plt.text(i, pos/2, f'{pos:.1%}', ha='center', va='center', fontweight='bold')
                plt.text(i, pos + neg/2, f'{neg:.1%}', ha='center', va='center', fontweight='bold')

            plt.tight_layout()
            plt.savefig('sentiment_summary_chart.png', dpi=300, bbox_inches='tight')
            plt.close()

            print("情感比例汇总图表已保存为 sentiment_summary_chart.png")

        except Exception as e:
            print(f"生成情感比例汇总图表时出错: {e}")

    def close(self):
        """关闭浏览器"""
        if self.driver:
            self.driver.quit()
            print("浏览器已关闭")

def main():
    """主函数"""
    print("=" * 60)
    print("微博关键词组搜索爬虫 - 按小时精确搜索 (已修正时间窗口)")
    print("新增功能: 按小时搜索并保存，每个小时独立文件")
    print("文件结构: data/年/年-月-日/小时.csv")
    print("已修正: 时间窗口显示为 '00时~01时' 等正确格式")
    print("=" * 60)

    # 配置参数 - 关键词组列表
    KEYWORD_GROUPS = [
        ["长沙打卡"],
        ["长沙打卡点"],
        ["长沙网红打卡点"],
    ]

    # 配置要爬取的年份
    YEAR = 2023

    # 最大页数（微博限制每页50条）
    MAX_PAGES_PER_GROUP = 50

    crawler = None
    try:
        crawler = WeiboKeywordCrawler()

        print("正在进行登录...")
        login_success = crawler.weibo_login()

        if not login_success:
            print("警告：登录可能未成功，将继续尝试爬取公开数据...")

        # 登录后等待一下，确保页面稳定
        print("登录完成，等待3秒确保页面稳定...")
        time.sleep(3)

        print("开始按小时爬取数据...")
        print(f"将爬取 {YEAR} 年全年数据，共 365 天 × 24 小时 = 8760 小时")
        print("每个小时最多爬取 50 页，预计数据量较大，请耐心等待...")

        # 按小时爬取数据
        all_posts = crawler.crawl_by_hour(
            KEYWORD_GROUPS,
            year=YEAR,
            max_pages_per_group=MAX_PAGES_PER_GROUP
        )

        if all_posts:
            print(f"\n爬取完成! 总共获取 {len(all_posts)} 条数据")
            print(f"数据已按小时保存到 data/{YEAR}/ 目录下")

            # 进行情感分析和词云图生成
            sentiment_results = crawler.analyze_sentiment_and_generate_wordclouds(all_posts, [YEAR])

            print(f"\n所有处理完成!")
            print(f"数据文件结构:")
            print(f"  data/{YEAR}/YYYY-MM-DD/HH.csv - 每个小时的原始数据")
            print(f"  data/summary/ - 汇总统计文件")
            print(f"  wordclouds_{YEAR}/ - 词云图文件")

        else:
            print("\n未找到相关微博数据")

    except KeyboardInterrupt:
        print("\n用户中断程序，正在保存已获取的数据...")
    except Exception as e:
        print(f"程序执行出错: {e}")
        import traceback
        traceback.print_exc()

    finally:
        if crawler:
            crawler.close()

if __name__ == "__main__":
    main()