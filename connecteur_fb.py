from time import sleep
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.keys import Keys
from urllib.parse import quote
from pymongo import MongoClient


EMAIL = "gofyyygirlsandra@gmail.com"
PASSWORD = "pass123word"
QUERY = "Jacques Chirac décès"
SCROLL_COUNT = 200
POST_LIMIT = 200  #nbr de posts

client = MongoClient("mongodb://localhost:27017/")
db = client["facebook_scraper"]
collection = db["posts"]

# Configuration de chrome pour évite la détection et que Selenium imite un utilisateur normal et pas auto
chrome_options = Options()
chrome_options.add_argument("--disable-notifications")
chrome_options.add_argument("--start-maximized")
chrome_options.add_argument("--disable-blink-features=AutomationControlled")
chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
chrome_options.add_experimental_option("useAutomationExtension", False)

prefs = {"profile.default_content_setting_values.notifications": 2}
chrome_options.add_experimental_option("prefs", prefs)


driver = webdriver.Chrome(options=chrome_options)
driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

try:
    driver.get("https://mbasic.facebook.com/")
    email_field = WebDriverWait(driver, 10).until(EC.visibility_of_element_located((By.NAME, "email")))
    password_input = driver.find_element(By.NAME, "pass")
    email_field.send_keys(EMAIL)
    password_input.send_keys(PASSWORD)
    password_input.submit()
    print("Login submitted!")

    # Je dois attendre un peu, car mon compte Facebook nécessite une confirmation par e-mail (effectuée manuellement).
    print("Wait 30–60 seconds for security check if needed...")
    sleep(40)

    url = "https://www.facebook.com/search/posts/?q=" + quote(QUERY)
    driver.get(url)
    sleep(5)

    for _ in range(SCROLL_COUNT):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        sleep(2)

    posts = driver.find_elements(By.XPATH, "//div[contains(@data-ad-preview,'message')]")
    print("Number of posts found:", len(posts))

    for post in posts[:POST_LIMIT]:
        post_data = {}
        #print("------ POST ------")
        try:
            text = post.find_element(By.XPATH, ".//span").text
            post_data["text"] = text
            #print("TEXT:", text[:300])
        except:
            #print("No text")
            post_data["text"] = None

        try:
            imgs = post.find_elements(By.XPATH, ".//img")
            image_url = None
            for img in imgs:
                src = img.get_attribute("src")
                if src and "http" in src and "profile" not in src:
                    print("IMAGE:", src)
                    image_url = src
                    break
            if not image_url:
                print("No image")
            post_data["image"] = image_url
        except:
            print("No image")
            post_data["image"] = None
        try:
            comments = post.find_elements(By.XPATH, ".//a[contains(@href,'/comments/')]")
            post_data["comments_count"] = len(comments)
        except:
            post_data["comments_count"] = 0

        collection.insert_one(post_data)
        print("Saved to MongoDB")

        #print("------------------")

    #input("Press Enter to close...")

finally:
    driver.quit()