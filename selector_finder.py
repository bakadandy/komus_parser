"""
Вспомогательный скрипт для определения CSS-селекторов на сайте komus-upakovka.ru
Открывает браузер и позволяет вручную изучить структуру страницы
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import time
import json


class SelectorFinder:
    """Помощник для поиска селекторов на сайте"""

    def __init__(self):
        self.driver = None
        self.selectors = {}

    def setup_driver(self):
        """Настройка драйвера"""
        print("Настройка браузера...")

        chrome_options = Options()
        chrome_options.add_argument('--start-maximized')

        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=chrome_options)

        print("✓ Браузер запущен")

    def test_search(self, test_articul='989387'):
        """Тест поиска товара"""
        print(f"\n{'=' * 70}")
        print(f"ТЕСТ ПОИСКА ТОВАРА: {test_articul}")
        print(f"{'=' * 70}\n")

        # Переход на главную
        url = 'https://www.komus-upakovka.ru'
        print(f"1. Переход на главную: {url}")
        self.driver.get(url)
        time.sleep(3)

        print("\n2. Поиск поля ввода для поиска...")
        print("   Попробуйте следующие селекторы:")

        search_selectors = [
            'input[type="search"]',
            'input[name="q"]',
            'input[name="search"]',
            '#search',
            '#search-input',
            '.search-input',
            'input[placeholder*="Поиск"]',
            'input[placeholder*="поиск"]',
        ]

        found_search = None
        for selector in search_selectors:
            try:
                element = self.driver.find_element(By.CSS_SELECTOR, selector)
                print(f"   ✓ НАЙДЕНО: {selector}")
                found_search = selector

                # Попытка ввода
                element.send_keys(test_articul)
                print(f"   ✓ Успешно введен текст: {test_articul}")
                self.selectors['search_input'] = selector
                break
            except:
                print(f"   ✗ НЕ НАЙДЕНО: {selector}")

        if not found_search:
            print("\n   ⚠️  ВНИМАНИЕ: Поле поиска не найдено автоматически!")
            print("   Откройте DevTools (F12) и найдите селектор вручную")
            input("\n   Нажмите Enter после того, как найдете селектор...")
            return

        time.sleep(2)

        print("\n3. Поиск кнопки поиска...")
        button_selectors = [
            'button[type="submit"]',
            '.search-button',
            '#search-button',
            'button.btn-search',
            '[type="submit"]',
        ]

        for selector in button_selectors:
            try:
                element = self.driver.find_element(By.CSS_SELECTOR, selector)
                print(f"   ✓ НАЙДЕНО: {selector}")
                element.click()
                print(f"   ✓ Кнопка нажата")
                self.selectors['search_button'] = selector
                break
            except:
                print(f"   ✗ НЕ НАЙДЕНО: {selector}")

        time.sleep(3)

        print("\n4. Поиск ссылки на товар в результатах...")
        result_selectors = [
            '.product-item a',
            '.catalog-item a',
            '.item-link',
            'a.product-link',
            '.product a',
            '.search-result a',
        ]

        for selector in result_selectors:
            try:
                elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    print(f"   ✓ НАЙДЕНО {len(elements)} элементов: {selector}")
                    print(f"   Первая ссылка: {elements[0].get_attribute('href')}")
                    elements[0].click()
                    self.selectors['search_result_link'] = selector
                    break
            except Exception as e:
                print(f"   ✗ НЕ НАЙДЕНО: {selector} ({e})")

        time.sleep(3)
        print(f"\n✓ Текущий URL: {self.driver.current_url}")

    def analyze_product_page(self):
        """Анализ страницы товара"""
        print(f"\n{'=' * 70}")
        print("АНАЛИЗ СТРАНИЦЫ ТОВАРА")
        print(f"{'=' * 70}\n")

        current_url = self.driver.current_url
        print(f"URL: {current_url}\n")

        # Словарь полей для поиска
        fields = {
            'articul': ['Артикул', 'Код', 'SKU', 'Article'],
            'name': ['Название', 'Наименование', 'Title'],
            'description': ['Описание', 'Description'],
            'material': ['Материал', 'Material'],
            'volume': ['Объем', 'Емкость', 'Volume', 'Capacity'],
            'height': ['Высота', 'Height'],
            'width': ['Ширина', 'Width'],
            'length': ['Длина', 'Length'],
            'color': ['Цвет', 'Color'],
            'pack_qty': ['В упаковке', 'Количество', 'Упаковка', 'Package'],
        }

        print("Поиск полей на странице:\n")

        for field, keywords in fields.items():
            print(f"{field.upper()}:")

            # h1 для названия
            if field == 'name':
                try:
                    h1 = self.driver.find_element(By.TAG_NAME, 'h1')
                    print(f"  ✓ h1: {h1.text[:50]}...")
                    self.selectors[field] = 'h1'
                    continue
                except:
                    pass

            # Поиск по тексту
            found = False
            for keyword in keywords:
                try:
                    # XPath поиск по тексту
                    xpath = f"//*[contains(text(), '{keyword}')]"
                    elements = self.driver.find_elements(By.XPATH, xpath)

                    if elements:
                        for elem in elements[:2]:  # Первые 2
                            try:
                                # Попытка получить значение из следующего элемента
                                parent = elem.find_element(By.XPATH, '..')
                                print(f"  ✓ Найдено '{keyword}': {parent.text[:100]}")
                                found = True
                            except:
                                pass
                except:
                    pass

            if not found:
                print(f"  ✗ Не найдено")

            print()

        # Поиск изображений
        print("ИЗОБРАЖЕНИЯ:")
        try:
            images = self.driver.find_elements(By.TAG_NAME, 'img')
            product_images = [img for img in images if img.get_attribute('src')
                              and 'product' in img.get_attribute('src').lower()]

            print(f"  ✓ Найдено {len(product_images)} изображений товара")
            for img in product_images[:3]:
                print(f"    - {img.get_attribute('src')}")
        except:
            print(f"  ✗ Не найдено")

    def interactive_mode(self):
        """Интерактивный режим для изучения страницы"""
        print(f"\n{'=' * 70}")
        print("ИНТЕРАКТИВНЫЙ РЕЖИМ")
        print(f"{'=' * 70}\n")
        print("Браузер открыт. Используйте DevTools (F12) для изучения элементов.")
        print("Команды:")
        print("  'url <адрес>' - открыть URL")
        print("  'test <селектор>' - проверить селектор")
        print("  'save' - сохранить найденные селекторы")
        print("  'exit' - выход")
        print()

        while True:
            cmd = input(">>> ").strip()

            if cmd == 'exit':
                break

            elif cmd.startswith('url '):
                url = cmd[4:]
                self.driver.get(url)
                print(f"✓ Открыт: {url}")

            elif cmd.startswith('test '):
                selector = cmd[5:]
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    print(f"✓ Найдено элементов: {len(elements)}")
                    for i, elem in enumerate(elements[:3], 1):
                        text = elem.text[:100] if elem.text else elem.get_attribute('outerHTML')[:100]
                        print(f"  {i}. {text}")
                except Exception as e:
                    print(f"✗ Ошибка: {e}")

            elif cmd == 'save':
                self.save_selectors()

            else:
                print("Неизвестная команда")

    def save_selectors(self):
        """Сохранение найденных селекторов"""
        if not self.selectors:
            print("Нет селекторов для сохранения")
            return

        print("\nНайденные селекторы:")
        print(json.dumps(self.selectors, indent=2, ensure_ascii=False))

        with open('selectors.json', 'w', encoding='utf-8') as f:
            json.dump(self.selectors, f, indent=2, ensure_ascii=False)

        print("\n✓ Селекторы сохранены в selectors.json")

        # Генерация кода для вставки
        print("\n" + "=" * 70)
        print("КОД ДЛЯ ВСТАВКИ В komus_parser.py:")
        print("=" * 70 + "\n")

        print("SELECTORS = {")
        for key, value in self.selectors.items():
            print(f"    '{key}': '{value}',")
        print("}")

    def run(self):
        """Главный метод"""
        try:
            self.setup_driver()

            # Тест поиска
            test_articul = input("Введите тестовый артикул (по умолчанию 989387): ").strip()
            if not test_articul:
                test_articul = '989387'

            self.test_search(test_articul)

            # Анализ страницы товара
            input("\nНажмите Enter для анализа страницы товара...")
            self.analyze_product_page()

            # Интерактивный режим
            input("\nНажмите Enter для входа в интерактивный режим...")
            self.interactive_mode()

        except KeyboardInterrupt:
            print("\n\n⚠️  Прервано пользователем")
        except Exception as e:
            print(f"\n✗ Ошибка: {e}")
        finally:
            if self.driver:
                print("\nЗакрытие браузера...")
                self.driver.quit()
                print("✓ Браузер закрыт")


if __name__ == '__main__':
    print("""
╔══════════════════════════════════════════════════════════════════╗
║         ПОИСК CSS-СЕЛЕКТОРОВ ДЛЯ KOMUS-UPAKOVKA.RU             ║
╚══════════════════════════════════════════════════════════════════╝

Этот скрипт поможет найти правильные CSS-селекторы для парсера.
    """)

    finder = SelectorFinder()
    finder.run()