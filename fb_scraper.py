from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from urllib.parse import quote
import urllib.request
import os
from pymongo import MongoClient
import time


# la partie config pourrait être dans un fichier config.py séparé for best practice
# mais puisque je vais copier le code dans un seul fichier j'ai fait met ici
load_dotenv()

EMAIL = os.getenv("EMAIL")
PASSWORD = os.getenv("PASSWORD")
QUERY = os.getenv("QUERY")
SAVE_DIR = os.getenv("SAVE_DIR")
POST_LIMIT = int(os.getenv("POST_LIMIT", 100))
SCROLL_COUNT = int(os.getenv("SCROLL_COUNT", 50))

# partie du mongodb aussi pour best practice doit être dans un fichier db_handler.py
client = MongoClient("mongodb://localhost:27017/")
db = client["facebook"]
collection = db["posts"]



chrome_options = Options()
chrome_options.add_argument("--disable-notifications")
chrome_options.add_argument("--start-maximized")
chrome_options.add_argument("--disable-blink-features=AutomationControlled")
chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
chrome_options.add_experimental_option("useAutomationExtension", False)

driver = webdriver.Chrome(options=chrome_options)


def login_facebook(driver):
    driver.get("https://mbasic.facebook.com/")
    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.NAME, "email"))).send_keys(EMAIL)
    driver.find_element(By.NAME, "pass").send_keys(PASSWORD)
    driver.find_element(By.NAME, "login").click()
    print("Login succ")
    time.sleep(10)

def search_posts(driver, query):
    url = f"https://mbasic.facebook.com/search/posts/?q={quote(query)}"
    driver.get(url)
    time.sleep(3)
    for _ in range(SCROLL_COUNT):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2)
    posts = driver.find_elements(By.XPATH, "//div[contains(@data-ft,'top_level_post_id')]")
    return posts[:POST_LIMIT]

def extract_post(post):
    data = {"text": "", "image": None}
    try:
        data["text"] = post.find_element(By.TAG_NAME, "p").text
    except:
        pass
    try:
        imgs = post.find_elements(By.TAG_NAME, "img")
        for img in imgs:
            src = img.get_attribute("src")
            if src and "profile" not in src:
                data["image"] = src
                break
    except:
        pass
    return data

def save_image(url):
    if not url:
        return None
    if not os.path.exists(SAVE_DIR):
        os.makedirs(SAVE_DIR)
    filename = os.path.join(SAVE_DIR, url.split("/")[-1])
    opener = urllib.request.build_opener()
    urllib.request.install_opener(opener)
    img_data = opener.open(url).read()
    with open(filename, "wb") as f:
        f.write(img_data)
    return filename

# main
login_facebook(driver)
posts = search_posts(driver, QUERY)

for post in posts:
    data = extract_post(post)
    if data["image"]:
        data["image_path"] = save_image(data["image"])
    data["query"] = QUERY
    collection.insert_one(data)
    print("Saved post:", data["text"][:50], "| Image:", data.get("image_path"))

driver.quit()
print("Done!")