
# Парсер товаров Komus-Upakovka.ru

Автоматический парсер карточек товаров с сайта https://www.komus-upakovka.ru с использованием Selenium.

## 📋 Возможности

- ✅ Поддержка входных файлов: Excel (.xlsx) и CSV
- ✅ Автоматический поиск товаров по артикулу
- ✅ Парсинг 10+ полей из карточки товара
- ✅ Автоматическое скачивание изображений
- ✅ Обработка динамической подгрузки контента
- ✅ Retry-механизм при ошибках
- ✅ Подробное логирование
- ✅ Случайные задержки для обхода антибот-систем
- ✅ Поддержка headless режима и proxy

---

## 🚀 Установка

### 1. Требования

- Python 3.8 или выше
- Google Chrome (последняя версия)

### 2. Установка зависимостей

Создайте виртуальное окружение (рекомендуется):

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

Установите необходимые пакеты:

```bash
pip install -r requirements.txt
```

**Содержимое requirements.txt:**

```
selenium==4.15.2
pandas==2.1.3
openpyxl==3.1.2
requests==2.31.0
webdriver-manager==4.0.1
```

### 3. Установка ChromeDriver

ChromeDriver устанавливается автоматически через `webdriver-manager`. Никаких дополнительных действий не требуется!

---

## ⚙️ Настройка

### 1. Подготовка входного файла

Создайте файл `input.xlsx` или `input.csv` со следующей структурой:

| Наименование | Артикул |
|-------------|---------|
| Упаковка для роллов ПЭТ РЛ-2 | 989387 |
| Упаковка для зелени Коррекс КР-3607/1 | 1112501 |

### 2. Настройка CSS-селекторов

**⚠️ ВАЖНО!** Перед первым запуском необходимо заполнить CSS-селекторы в классе `Config`:

Откройте сайт https://www.komus-upakovka.ru в браузере, найдите товар и используйте инспектор элементов (F12), чтобы определить селекторы для:

```python
SELECTORS = {
    # Поиск
    'search_input': 'input[type="search"]',  # Поле поиска на главной
    'search_button': 'button[type="submit"]',  # Кнопка поиска
    'search_result_link': '.product-item a',  # Ссылка на товар в результатах
    
    # Карточка товара
    'articul': '.product-code',
    'name': 'h1.product-title',
    'description': '.product-description',
    # ... и так далее
}
```

**Как найти селектор:**
1. Откройте страницу товара
2. Нажмите F12 → выберите инструмент выбора элемента (стрелка)
3. Кликните на нужный элемент
4. В консоли скопируйте селектор (ПКМ → Copy → Copy selector)

### 3. Настройка параметров

В классе `Config` вы можете настроить:

```python
class Config:
    # Файлы
    INPUT_FILE = 'input.xlsx'  # Входной файл
    OUTPUT_FILE = 'output.xlsx'  # Выходной файл
    
    # Прямой URL (если известен шаблон)
    URL_TEMPLATE = ''  # Например: 'https://site.ru/item/{articul}/'
    
    # Настройки браузера
    HEADLESS = False  # True = без GUI (фоновый режим)
    PROXY = None  # 'http://user:pass@host:port'
    
    # Парсинг
    SAVE_IMAGES = True  # Скачивать изображения
    DELAY_MIN = 1  # Минимальная задержка (сек)
    DELAY_MAX = 3  # Максимальная задержка (сек)
    MAX_RETRIES = 3  # Количество попыток при ошибке
```

---

## 🎯 Использование

### Базовый запуск

```bash
python komus_parser.py
```

### Запуск с настройками

**Headless режим (без окна браузера):**

Измените в коде:
```python
HEADLESS = True
```

**С proxy:**

```python
PROXY = 'http://username:password@proxy.example.com:8080'
```

**Без скачивания изображений:**

```python
SAVE_IMAGES = False
```

---

## 📊 Результаты

### Выходной файл `output.xlsx`

| articul | name | description | material | volume | height | width | length | color | pack_qty | image_urls | source_url |
|---------|------|-------------|----------|--------|--------|-------|--------|-------|----------|-----------|------------|
| 989387 | Упаковка... | Описание... | ПЭТ | 500мл | 10см | 15см | 20см | Прозрачный | 440шт | url1;url2 | https://... |

### Папка `images/`

```
images/
├── 989387_1.jpg
├── 989387_2.jpg
├── 1112501_1.jpg
└── ...
```

### Лог-файл `errors.log`

Содержит подробную информацию о процессе парсинга и ошибках.

---

## 🔧 Расширенная настройка

### 1. Авторизация на сайте

Если сайт требует авторизацию, добавьте метод в класс `KomusParser`:

```python
def login(self, username, password):
    """Авторизация на сайте"""
    self.driver.get('https://www.komus-upakovka.ru/login')
    
    # Найти поля логина
    login_input = self.driver.find_element(By.CSS_SELECTOR, '#username')
    pass_input = self.driver.find_element(By.CSS_SELECTOR, '#password')
    
    # Ввести данные
    login_input.send_keys(username)
    pass_input.send_keys(password)
    
    # Нажать кнопку входа
    submit = self.driver.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
    submit.click()
    
    time.sleep(3)
```

И вызовите в методе `run()` после `setup_driver()`:
```python
self.login('your_username', 'your_password')
```

### 2. Обработка Captcha

Для обхода капчи можно использовать:

**2Captcha (платный сервис):**

```bash
pip install 2captcha-python
```

```python
from twocaptcha import TwoCaptcha

solver = TwoCaptcha('YOUR_API_KEY')
result = solver.recaptcha(
    sitekey='6Le-wvkSAAAAAPBMRTvw0Q4Muexq9bi0DJwx_mJ-',
    url='https://www.komus-upakovka.ru'
)
```

### 3. Использование разных браузеров

**Firefox:**

```python
from selenium.webdriver.firefox.service import Service as FirefoxService
from webdriver_manager.firefox import GeckoDriverManager

self.driver = webdriver.Firefox(service=FirefoxService(GeckoDriverManager().install()))
```

---

## ⚠️ Распространенные проблемы

### 1. `ChromeDriver не найден`

**Решение:**
- Убедитесь, что установлен `webdriver-manager`
- Проверьте подключение к интернету
- Вручную скачайте ChromeDriver с https://chromedriver.chromium.org/

### 2. `TimeoutException: элемент не найден`

**Решение:**
- Проверьте правильность CSS-селекторов
- Увеличьте `TIMEOUT` в Config
- Отключите headless режим для отладки

### 3. `Блокировка IP / Captcha`

**Решение:**
- Увеличьте задержки (`DELAY_MIN`, `DELAY_MAX`)
- Используйте proxy
- Настройте User-Agent и другие заголовки

### 4. `Ошибка при чтении Excel`

**Решение:**
```bash
pip install --upgrade openpyxl pandas
```

### 5. `SSL Certificate Error`

**Решение:**
Добавьте в Chrome options:
```python
chrome_options.add_argument('--ignore-certificate-errors')
```

---

## 📝 Логирование

Парсер создает подробные логи:

```
2024-11-10 10:30:15 - INFO - Загрузка данных из input.xlsx...
2024-11-10 10:30:16 - INFO - Загружено 150 артикулов
2024-11-10 10:30:17 - INFO - Настройка Chrome WebDriver...
2024-11-10 10:30:20 - INFO - [1/150] Обработка: 989387
2024-11-10 10:30:25 - INFO - Поиск товара: 989387
2024-11-10 10:30:30 - INFO - ✓ Товар 989387 успешно спарсен
```

---

## 🛡️ Этические рекомендации

1. **Соблюдайте robots.txt** сайта
2. **Не перегружайте сервер** - используйте разумные задержки
3. **Не используйте данные** в коммерческих целях без разрешения
4. **Уважайте авторские права** на контент и изображения
5. **Ознакомьтесь с ToS** сайта перед парсингом

---

## 📄 Лицензия

MIT License - свободное использование с указанием авторства.

---

## 🤝 Поддержка

При возникновении вопросов:
1. Проверьте раздел "Распространенные проблемы"
2. Изучите логи в `errors.log`
3. Запустите в режиме с окном (`HEADLESS = False`) для отладки

---

## 📚 Дополнительные ресурсы

- [Selenium Documentation](https://www.selenium.dev/documentation/)
- [CSS Selectors Cheat Sheet](https://www.w3schools.com/cssref/css_selectors.php)
- [XPath Tutorial](https://www.w3schools.com/xml/xpath_intro.asp)
- [Chrome DevTools](https://developer.chrome.com/docs/devtools/)

---
