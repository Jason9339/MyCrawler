# -*- coding: utf-8 -*-
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    NoSuchElementException, TimeoutException, ElementClickInterceptedException,
    StaleElementReferenceException
)
import time
import re
import os
import csv
import json
import requests
from collections import OrderedDict

# =========================
# 初始化 Selenium
# =========================
options = webdriver.ChromeOptions()
options.add_argument("--disable-gpu")
options.add_argument("--window-size=1920,1080")
options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
options.set_capability("acceptInsecureCerts", True)
driver = webdriver.Chrome(options=options)
wait = WebDriverWait(driver, 20)

# =========================
# 參數與輸出路徑
# =========================
START_URL = "https://contentdm.lib.nccu.edu.tw/digital/collection/lclma/search"
MAX_RECORDS = 5000

OUT_DIR = "./lclma_metadata"
JSON_DIR = os.path.join(OUT_DIR, "json")
CSV_PATH = os.path.join(OUT_DIR, "metadata.csv")
os.makedirs(JSON_DIR, exist_ok=True)

# =========================
# 小工具
# =========================
def safe_click(element, message="Clicking element"):
    try:
        print(message)
        driver.execute_script("arguments[0].scrollIntoView(true);", element)
        driver.execute_script("arguments[0].click();", element)
        time.sleep(1.2)
        return True
    except Exception as e:
        print(f"Error clicking element: {e}")
        return False

def scroll_page():
    try:
        print("Simulating page scroll to trigger visibility...")
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(0.8)
        driver.execute_script("window.scrollTo(0, 0);")
        time.sleep(0.8)
    except Exception as e:
        print(f"Error scrolling page: {e}")

def extract_id_from_url(url: str):
    m = re.search(r"/id/(\d+)", url)
    return int(m.group(1)) if m else None

def extract_rec_from_url(url: str):
    m = re.search(r"/rec/(\d+)", url)
    return m.group(1) if m else None

def extract_collection_from_url(url: str, default="lclma"):
    m = re.search(r"/collection/([^/]+)/", url)
    return m.group(1) if m else default

def get_text(el):
    return el.get_attribute("innerText").strip() if el else ""

def get_text_or_empty(css: str):
    try:
        el = driver.find_element(By.CSS_SELECTOR, css)
        return el.get_attribute("innerText").strip()
    except Exception:
        return ""

def parse_metadata_table_css(root_css: str):
    """
    解析指定區塊下的 <table data-id="metadataTable">，回傳 OrderedDict
    """
    try:
        table = driver.find_element(By.CSS_SELECTOR, root_css + " table[data-id='metadataTable']")
    except Exception:
        return OrderedDict()

    rows = table.find_elements(By.CSS_SELECTOR, "tbody tr")
    data = OrderedDict()
    for r in rows:
        try:
            key_el = r.find_element(By.CSS_SELECTOR, "td.ItemMetadata-key")
            val_el = r.find_element(By.CSS_SELECTOR, "td.field-value")
        except Exception:
            continue

        key = get_text(key_el)
        spans = val_el.find_elements(By.CSS_SELECTOR, "span")
        if spans:
            vals = []
            for s in spans:
                t = get_text(s)
                if t:
                    vals.append(t)
            value = "\n".join(vals) if vals else get_text(val_el)
        else:
            value = get_text(val_el)

        # 避免重複鍵名覆蓋
        k = key
        i = 2
        while k in data:
            k = f"{key} ({i})"
            i += 1
        data[k] = value
    return data

def parse_object_detail_metadata():
    # 左側主欄：「物件的詳細資料」
    return parse_metadata_table_css("div#compoundObjectDescription, div.ItemView-panelContainer .object-description")

def parse_item_description_metadata():
    # 左側主欄：「Item Description」（逐頁可能不同）
    return parse_metadata_table_css("div#compoundItemDescription, div.ItemView-panelContainer .item-description")

def singleitem_api(collection: str, item_id: int):
    api_url = f"https://contentdm.lib.nccu.edu.tw/digital/api/singleitem/collection/{collection}/id/{item_id}"
    try:
        r = requests.get(api_url, timeout=20)
        r.raise_for_status()
        return r.json()
    except Exception:
        return None

# 嚴格沿用你的 ID 規則
def compute_first_info_id(image_id: int, compound_item_count: int) -> int:
    return int(image_id) - int(compound_item_count)

def info_id_for_index(first_info_id: int, current_index: int) -> int:
    return int(first_info_id) + int(current_index)

# —— 下一筆導航：挑對「未 disabled」的 Next record 按鈕 ——
def find_next_record_button():
    """
    頁面上有兩組 Next record；挑一顆「存在且未 disabled」的 button（不是內層 span）。
    取最後一顆，實務上較穩。
    """
    btns = driver.find_elements(By.CSS_SELECTOR, "button.ItemViewPager-angle[aria-label='Next record']")
    candidates = [b for b in btns if not b.get_attribute("disabled")]
    if not candidates:
        return None
    return candidates[-1]

def goto_next_record():
    """
    先點擊 JS，再以「URL 變化」為主、內容(H1/ID)變化為備援來判斷是否成功換到下一筆。
    """
    old_url = driver.current_url
    old_id  = extract_id_from_url(old_url)
    old_h1  = get_text_or_empty("h1.ItemTitle-primaryTitle")

    for attempt in range(3):
        btn = find_next_record_button()
        if not btn:
            print("Next record button not found or disabled.")
            return False

        try:
            driver.execute_script("arguments[0].scrollIntoView(true);", btn)
            driver.execute_script("arguments[0].click();", btn)
        except StaleElementReferenceException:
            time.sleep(0.8)
            continue

        # 主要：URL 變化
        try:
            WebDriverWait(driver, 10).until(lambda d: d.current_url != old_url)
            return True
        except TimeoutException:
            # 備援：內容變化（有時 URL 形式不變）
            time.sleep(1.2)
            new_url = driver.current_url
            new_id  = extract_id_from_url(new_url)
            new_h1  = get_text_or_empty("h1.ItemTitle-primaryTitle")
            if (new_id and new_id != old_id) or (new_h1 and new_h1 != old_h1):
                return True

        time.sleep(1.0)

    print("Failed to advance to next record after retries.")
    return False

# =========================
# 進入搜尋頁 → 點第一筆
# =========================
driver.get(START_URL)
print("Opened search page, waiting for it to load...")

try:
    print("Looking for search results...")
    search_results = WebDriverWait(driver, 10).until(
        EC.presence_of_all_elements_located((By.CSS_SELECTOR, "a.SearchResult-container[href*='/digital/collection/lclma/id/']"))
    )
    if search_results:
        print(f"Found {len(search_results)} search results. Clicking the first one...")
        safe_click(search_results[0], "Clicking first search result")
        WebDriverWait(driver, 10).until(EC.url_contains("/digital/collection/lclma/id/"))
    else:
        raise Exception("No search results found")
except Exception as e:
    print(f"Error finding search results: {e}")
    driver.quit()
    raise

time.sleep(1.2)
scroll_page()

# =========================
# CSV 準備（記錄層級為一列）
# =========================
csv_file = open(CSV_PATH, "w", encoding="utf-8", newline="")
csv_writer = csv.writer(csv_file)
csv_header_written = False
dynamic_headers = []  # 依「物件的詳細資料」欄位動態擴充

processed_ids = set()
items_processed = 0

try:
    while items_processed < MAX_RECORDS:
        # 當前 URL 與基本資訊
        current_url = driver.current_url
        print(f"Current URL: {current_url}")

        image_id = extract_id_from_url(current_url)
        if not image_id:
            print(f"Cannot extract ID from URL: {current_url}")
            break

        rec_match = re.search(r'rec/(\d+)', current_url)
        rec_number = rec_match.group(1) if rec_match else f"id_{image_id}"

        if image_id in processed_ids:
            print(f"Already processed ID {image_id}, skipping to next")
        else:
            processed_ids.add(image_id)
            items_processed += 1
            print(f"Processing item #{items_processed}: rec_{rec_number}, image ID: {image_id}")

            collection_match = re.search(r'collection/([^/]+)', current_url)
            collection = collection_match.group(1) if collection_match else "lclma"

            # 模擬滾動，讓 DOM 穩定
            scroll_page()

            # 主要標題
            try:
                primary_title = get_text(wait.until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "h1.ItemTitle-primaryTitle"))
                ))
            except TimeoutException:
                primary_title = ""

            # 抓「物件的詳細資料」（記錄層級）
            object_meta = parse_object_detail_metadata()

            # =========================
            # 第一遍：計算圖片張數並記錄所有圖片的 URL ID
            # =========================
            processed_compound_ids = set()
            compound_item_ids = []
            compound_item_count = 0

            print("First pass: Counting total images in this record...")
            while True:
                cur_url = driver.current_url
                compound_image_id = extract_id_from_url(cur_url)

                if compound_image_id:
                    if compound_image_id in processed_compound_ids:
                        print(f"Compound item ID {compound_image_id} already processed, stopping first pass")
                        break
                    processed_compound_ids.add(compound_image_id)
                    compound_item_count += 1
                    compound_item_ids.append(compound_image_id)
                    print(f"Found compound item {compound_item_count}, ID: {compound_image_id}")
                else:
                    print("Could not extract compound item ID from URL")
                    break

                try:
                    next_image_button = WebDriverWait(driver, 5).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "button.cdm-btn.btn.btn-default span.fa-chevron-right"))
                    )
                except TimeoutException:
                    print("No next image button found, assuming single image or end of images")
                    break

                if next_image_button.get_attribute("disabled"):
                    print("Next image button is disabled, reached the last image")
                    break

                old_url = driver.current_url
                safe_click(next_image_button, "Clicking next image button")
                try:
                    WebDriverWait(driver, 5).until(lambda d: d.current_url != old_url)
                    print("Successfully switched to next image")
                except TimeoutException:
                    print("URL didn't change after clicking next image button, reached the last image")
                    break

            print(f"Total compound items in this record: {compound_item_count}")

            # 嚴格沿用你的規則：first_info_id = image_id - compound_item_count
            first_info_id = int(image_id) - compound_item_count
            print(f"Calculated first info.json ID: {first_info_id}")

            # =========================
            # 第二遍：回到第一張圖片
            # =========================
            print("Second pass: Navigating back to the first image...")
            while True:
                try:
                    prev_image_button = WebDriverWait(driver, 5).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "button.cdm-btn.btn.btn-default span.fa-chevron-left"))
                    )
                except TimeoutException:
                    print("No previous image button found, assuming already at the first image")
                    break

                if prev_image_button.get_attribute("disabled"):
                    print("Previous image button is disabled, reached the first image")
                    break

                old_url = driver.current_url
                safe_click(prev_image_button, "Clicking previous image button")
                try:
                    WebDriverWait(driver, 5).until(lambda d: d.current_url != old_url)
                    print("Successfully switched to previous image")
                except TimeoutException:
                    print("URL didn't change after clicking previous image button, reached the first image")
                    break

            # =========================
            # 第三遍：遍歷並抓取 metadata（不抓圖片）
            # =========================
            processed_compound_ids = set()
            current_index = 0
            pages = []

            print("Third pass: Collecting per-page metadata...")
            while current_index < compound_item_count:
                cur_url = driver.current_url
                compound_image_id = extract_id_from_url(cur_url)
                if compound_image_id:
                    if compound_image_id in processed_compound_ids:
                        print(f"Compound item ID {compound_image_id} already processed, stopping third pass")
                        break
                    processed_compound_ids.add(compound_image_id)
                    print(f"Processing compound item {current_index + 1}, URL ID: {compound_image_id}")

                    # 用你的規則算 info_id
                    info_id = first_info_id + current_index
                    print(f"Calculated info.json ID for this page: {info_id}")

                    # 擷取此頁的 Item Description（若有）
                    item_desc_meta = parse_item_description_metadata()

                    pages.append({
                        "page_index": current_index,
                        "url_id": compound_image_id,
                        "info_id": info_id,
                        "item_description": item_desc_meta
                    })

                    current_index += 1
                else:
                    print("Could not extract compound item ID from URL")
                    break

                if current_index >= compound_item_count:
                    break

                try:
                    next_image_button = WebDriverWait(driver, 5).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "button.cdm-btn.btn.btn-default span.fa-chevron-right"))
                    )
                except TimeoutException:
                    print("No next image button found, assuming end of images")
                    break

                if next_image_button.get_attribute("disabled"):
                    print("Next image button is disabled, reached the last image")
                    break

                old_url = driver.current_url
                safe_click(next_image_button, "Clicking next image button")
                try:
                    WebDriverWait(driver, 5).until(lambda d: d.current_url != old_url)
                    print("Successfully switched to next image")
                except TimeoutException:
                    print("URL didn't change after clicking next image button, reached the last image")
                    break

            print(f"Processed {current_index} compound items in total for this record")

            # 也把 SingleItem API 的原始 JSON 存一份（記錄層級）
            api_raw = singleitem_api(collection, image_id)

            # —— 輸出 JSON（每記錄一檔）——
            record_json = {
                "rec": rec_number,
                "id": image_id,
                "collection": collection,
                "url": current_url,
                "primary_title": primary_title,
                "compound_item_count": compound_item_count,
                "compound_item_ids": compound_item_ids,
                "first_info_id_by_rule": first_info_id,
                "object_detail_metadata": object_meta,
                "pages": pages,
                "singleitem_api_raw": api_raw
            }
            json_path = os.path.join(JSON_DIR, f"rec_{rec_number}.json")
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(record_json, f, ensure_ascii=False, indent=2)
            print(f"JSON saved: {json_path}")

            # —— 輸出 CSV（記錄層級，每記錄一列；欄位依 object_meta 動態擴充）——
            for k in object_meta.keys():
                if k not in dynamic_headers:
                    dynamic_headers.append(k)
            if not csv_header_written:
                csv_writer.writerow(["rec", "id", "collection", "url", "primary_title", "compound_item_count"] + dynamic_headers)
                csv_header_written = True
            row = [rec_number, image_id, collection, current_url, primary_title, compound_item_count] + \
                  [object_meta.get(h, "") for h in dynamic_headers]
            csv_writer.writerow(row)

        # =========================
        # 導航到下一個記錄（穩定版）
        # =========================
        print("Looking for next record button...")
        if not goto_next_record():
            print("Might be at the last record or button is not in DOM")
            break

        print("Waiting for next record to load...")
        time.sleep(5)
        scroll_page()
        try:
            WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "button.ItemImage-expandButton"))
            )
            print("Next record loaded")
        except TimeoutException:
            print("Next record not fully loaded after navigating")

except KeyboardInterrupt:
    print("\nScript interrupted by user. Closing browser...")
except Exception as e:
    print(f"An unexpected error occurred: {e}")
    import traceback
    traceback.print_exc()
finally:
    try:
        csv_file.close()
    except Exception:
        pass
    driver.quit()
    print("Browser closed. Metadata collection completed.")
