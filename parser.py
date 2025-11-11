import os
import time
import random
import logging
import requests
from urllib.parse import urljoin, urlparse
from typing import List, Dict, Optional
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager


# ============================================================================
# НАСТРОЙКИ (КОНФИГУРАЦИЯ)
# ============================================================================

class Config:
    """Класс с настройками парсера"""

    # Входные/выходные файлы
    INPUT_FILE = 'для сайта.xls'  # или 'input.csv'
    OUTPUT_FILE = 'output.csv'
    IMAGES_FOLDER = 'images'
    ERROR_LOG = 'errors.log'

    # Настройки сайта
    BASE_URL = 'https://www.komus-upakovka.ru'
    SEARCH_URL = 'https://www.komus-upakovka.ru'

    # URL шаблон для прямого доступа (если известен формат)
    # Пример: 'https://www.komus-upakovka.ru/catalog/item/{articul}/'
    # Если пусто - будет использован поиск
    URL_TEMPLATE = ''  # Оставить пустым для использования поиска

    # CSS Селекторы (ТРЕБУЕТСЯ ЗАПОЛНИТЬ ПОСЛЕ ИЗУЧЕНИЯ САЙТА)
    SELECTORS = {
        # Поиск на главной странице
        'search_input': 'input[type="search"], input[name="q"], #search-input',
        'search_button': 'button[type="submit"], .search-button, #search-button',
        'search_result_link': '.product-item a, .catalog-item a, .item-link',

        # Поля карточки товара
        'articul': '.product-code, .article, [data-articul]',
        'name': 'h1, .product-title, .product-name',
        'description': '.product-description, .description, .product-text',
        'material': '.material, [data-material], .product-material',
        'volume': '.volume, .capacity, [data-volume]',
        'height': '.height, [data-height]',
        'width': '.width, [data-width]',
        'length': '.length, [data-length]',
        'color': '.color, [data-color], .product-color',
        'pack_qty': '.pack-quantity, .quantity-pack, [data-pack]',
        'images': 'img.product-image, .gallery img, .product-gallery img',
    }

    # Настройки браузера
    HEADLESS = False  # True для работы без GUI
    PROXY = None  # Формат: 'http://user:pass@host:port'
    MAX_RETRIES = 3
    TIMEOUT = 10  # секунд

    # Настройки парсинга
    SAVE_IMAGES = True
    DELAY_MIN = 1  # минимальная задержка между запросами (сек)
    DELAY_MAX = 3  # максимальная задержка между запросами (сек)


# ============================================================================
# НАСТРОЙКА ЛОГИРОВАНИЯ
# ============================================================================

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(Config.ERROR_LOG, encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


# ============================================================================
# КЛАСС ПАРСЕРА
# ============================================================================

class KomusParser:
    """Класс для парсинга товаров с komus-upakovka.ru"""

    def __init__(self):
        """Инициализация парсера"""
        self.driver = None
        self.results = []

    def setup_driver(self):
        """Настройка Selenium WebDriver"""
        logger.info("Настройка Chrome WebDriver...")

        chrome_options = Options()

        if Config.HEADLESS:
            chrome_options.add_argument('--headless')

        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')

        if Config.PROXY:
            chrome_options.add_argument(f'--proxy-server={Config.PROXY}')

        # Отключение уведомлений
        prefs = {
            "profile.default_content_setting_values.notifications": 2,
            "profile.default_content_settings.popups": 0,
        }
        chrome_options.add_experimental_option("prefs", prefs)

        try:
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.driver.maximize_window()
            logger.info("WebDriver успешно настроен")
        except Exception as e:
            logger.error(f"Ошибка при настройке WebDriver: {e}")
            raise

    def load_input_data(self) -> pd.DataFrame:
        """Загрузка входных данных из Excel или CSV"""
        logger.info(f"Загрузка данных из {Config.INPUT_FILE}...")

        try:
            if Config.INPUT_FILE.endswith('.csv'):
                df = pd.read_csv(Config.INPUT_FILE)
            else:
                df = pd.read_excel(Config.INPUT_FILE, sheet_name='Sheet1')

            logger.info(f"Загружено {len(df)} артикулов")
            return df
        except Exception as e:
            logger.error(f"Ошибка при загрузке входного файла: {e}")
            raise

    def random_delay(self):
        """Случайная задержка между запросами"""
        delay = random.uniform(Config.DELAY_MIN, Config.DELAY_MAX)
        time.sleep(delay)

    def safe_find_element(self, selector: str, timeout: int = None) -> Optional[str]:
        """Безопасный поиск элемента с возвратом текста"""
        if timeout is None:
            timeout = Config.TIMEOUT

        try:
            wait = WebDriverWait(self.driver, timeout)
            element = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)))
            return element.text.strip()
        except (TimeoutException, NoSuchElementException):
            return ''

    def safe_find_elements(self, selector: str) -> List[str]:
        """Безопасный поиск множества элементов"""
        try:
            elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
            return [elem.get_attribute('src') or elem.get_attribute('href') for elem in elements]
        except Exception:
            return []

    def search_product(self, articul: str) -> bool:
        """Поиск товара через форму поиска"""
        logger.info(f"Поиск товара: {articul}")

        try:
            # Переход на главную
            self.driver.get(Config.SEARCH_URL)
            self.random_delay()

            # Поиск поля ввода
            search_input = WebDriverWait(self.driver, Config.TIMEOUT).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, Config.SELECTORS['search_input']))
            )

            # Ввод артикула
            search_input.clear()
            search_input.send_keys(articul)
            self.random_delay()

            # Нажатие кнопки поиска или Enter
            try:
                search_button = self.driver.find_element(By.CSS_SELECTOR, Config.SELECTORS['search_button'])
                search_button.click()
            except:
                search_input.send_keys(Keys.RETURN)

            self.random_delay()

            # Клик по первому результату
            first_result = WebDriverWait(self.driver, Config.TIMEOUT).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, Config.SELECTORS['search_result_link']))
            )
            first_result.click()
            self.random_delay()

            logger.info(f"Товар найден: {articul}")
            return True

        except Exception as e:
            logger.error(f"Ошибка при поиске товара {articul}: {e}")
            return False

    def get_product_url(self, articul: str) -> Optional[str]:
        """Получение URL товара по шаблону или поиску"""
        if Config.URL_TEMPLATE:
            return Config.URL_TEMPLATE.format(articul=articul)
        return None

    def parse_product_page(self, articul: str, name_from_input: str) -> Dict:
        """Парсинг страницы товара"""
        logger.info(f"Парсинг карточки товара: {articul}")

        product_data = {
            'articul': articul,
            'name': name_from_input,
            'description': '',
            'material': '',
            'volume': '',
            'height': '',
            'width': '',
            'length': '',
            'color': '',
            'pack_qty': '',
            'image_urls': '',
            'source_url': self.driver.current_url
        }

        try:
            # Парсинг всех полей
            product_data['name'] = self.safe_find_element(Config.SELECTORS['name']) or name_from_input
            product_data['description'] = self.safe_find_element(Config.SELECTORS['description'])
            product_data['material'] = self.safe_find_element(Config.SELECTORS['material'])
            product_data['volume'] = self.safe_find_element(Config.SELECTORS['volume'])
            product_data['height'] = self.safe_find_element(Config.SELECTORS['height'])
            product_data['width'] = self.safe_find_element(Config.SELECTORS['width'])
            product_data['length'] = self.safe_find_element(Config.SELECTORS['length'])
            product_data['color'] = self.safe_find_element(Config.SELECTORS['color'])
            product_data['pack_qty'] = self.safe_find_element(Config.SELECTORS['pack_qty'])

            # Сбор изображений
            image_elements = self.safe_find_elements(Config.SELECTORS['images'])
            absolute_urls = [urljoin(Config.BASE_URL, url) for url in image_elements if url]
            product_data['image_urls'] = '; '.join(absolute_urls)

            # Скачивание изображений
            if Config.SAVE_IMAGES and absolute_urls:
                self.download_images(articul, absolute_urls)

            logger.info(f"✓ Товар {articul} успешно спарсен")

        except Exception as e:
            logger.error(f"Ошибка при парсинге товара {articul}: {e}")

        return product_data

    def download_images(self, articul: str, urls: List[str]):
        """Скачивание изображений товара"""
        if not os.path.exists(Config.IMAGES_FOLDER):
            os.makedirs(Config.IMAGES_FOLDER)

        for idx, url in enumerate(urls, 1):
            try:
                response = requests.get(url, timeout=10)
                if response.status_code == 200:
                    # Определение расширения файла
                    ext = os.path.splitext(urlparse(url).path)[1] or '.jpg'
                    filename = f"{articul}_{idx}{ext}"
                    filepath = os.path.join(Config.IMAGES_FOLDER, filename)

                    with open(filepath, 'wb') as f:
                        f.write(response.content)

                    logger.info(f"  └─ Изображение сохранено: {filename}")
            except Exception as e:
                logger.error(f"  └─ Ошибка при скачивании изображения {url}: {e}")

    def process_product(self, articul: str, name: str, retries: int = 0) -> Optional[Dict]:
        """Обработка одного товара с повторными попытками"""
        if retries >= Config.MAX_RETRIES:
            logger.error(f"✗ Превышено количество попыток для {articul}")
            return None

        try:
            # Попытка прямого URL
            direct_url = self.get_product_url(articul)

            if direct_url:
                logger.info(f"Переход по прямой ссылке: {direct_url}")
                self.driver.get(direct_url)
                self.random_delay()
            else:
                # Поиск через форму
                if not self.search_product(articul):
                    return None

            # Парсинг страницы
            product_data = self.parse_product_page(articul, name)
            return product_data

        except Exception as e:
            logger.error(f"Ошибка при обработке {articul} (попытка {retries + 1}): {e}")
            return self.process_product(articul, name, retries + 1)

    def save_results(self):
        """Сохранение результатов в Excel"""
        logger.info(f"Сохранение результатов в {Config.OUTPUT_FILE}...")

        try:
            df = pd.DataFrame(self.results)
            df.to_excel(Config.OUTPUT_FILE, index=False, engine='openpyxl')
            logger.info(f"✓ Результаты сохранены: {len(self.results)} товаров")
        except Exception as e:
            logger.error(f"Ошибка при сохранении результатов: {e}")

    def run(self):
        """Главный метод запуска парсера"""
        logger.info("=" * 70)
        logger.info("ЗАПУСК ПАРСЕРА KOMUS-UPAKOVKA.RU")
        logger.info("=" * 70)

        try:
            # Загрузка данных
            input_df = self.load_input_data()

            # Настройка WebDriver
            self.setup_driver()

            # Обработка каждого артикула
            total = len(input_df)
            for idx, row in input_df.iterrows():
                articul = str(row['Артикул']).strip()
                name = str(row['Наименование']).strip()

                logger.info(f"\n[{idx + 1}/{total}] Обработка: {articul} - {name}")

                product_data = self.process_product(articul, name)

                if product_data:
                    self.results.append(product_data)

                # Задержка между товарами
                if idx < total - 1:
                    self.random_delay()

            # Сохранение результатов
            self.save_results()

            logger.info("\n" + "=" * 70)
            logger.info(f"ПАРСИНГ ЗАВЕРШЕН! Обработано: {len(self.results)}/{total}")
            logger.info("=" * 70)

        except KeyboardInterrupt:
            logger.warning("\n⚠ Парсинг прерван пользователем")
            self.save_results()
        except Exception as e:
            logger.error(f"Критическая ошибка: {e}")
        finally:
            if self.driver:
                self.driver.quit()
                logger.info("WebDriver закрыт")


# ============================================================================
# ТОЧКА ВХОДА
# ============================================================================

if __name__ == '__main__':
    parser = KomusParser()
    parser.run()