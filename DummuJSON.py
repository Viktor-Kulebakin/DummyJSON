import requests
from abc import ABC, abstractmethod, ABCMeta
from typing import List, Dict, Any, Optional

class SingletonMeta(ABCMeta):
    _instances: Dict[type, object] = {}

    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            instance = super().__call__(*args, **kwargs)
            cls._instances[cls] = instance
        return cls._instances[cls]

class BaseModel(ABC):
    @abstractmethod
    def get_data(self, categories: List[str]) -> Optional[Dict[str, Any]]:
        pass

    @abstractmethod
    def transform_data(self, raw_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        pass

class DummyJSONModel(BaseModel, metaclass=SingletonMeta):
    
    BASE_URL = "https://dummyjson.com/products/category"
    
    MAX_LIMIT_PER_REQUEST = 100 

    def __init__(self, timeout: int = 10):
        self.timeout = timeout

    def get_data(self, categories: List[str]) -> Optional[Dict[str, Any]]:
        all_products = []
        
        print(f"[INFO] Начинаю сбор данных для категорий: {categories}")
        
        for category in categories:
            try:
                url = f"{self.BASE_URL}/{category}"
                
                response = requests.get(url, params={'limit': 10}, timeout=self.timeout)
                response.raise_for_status() # проверка на HTTP-ошибки (404, 500 и т.д.)
                
                data = response.json()
                
                # ---ПРОВЕРКА ---
                if 'products' not in data or not isinstance(data['products'], list):
                    print(f"[FATAL ERROR] Структура JSON сломана для категории '{category}'. Данные: {data}")
                    continue 
                
                products_from_server = data['products']
                
                print(f"[DEBUG] Найдено объектов типа dict в списке: {[type(x) for x in products_from_server[:1]]}")
                
                # Добавляем товары в общий котел
                count_before = len(all_products)
                all_products.extend(products_from_server)
                count_after = len(all_products)
                
                print(f"[INFO] Накоплено товаров: было {count_before}, стало {count_after}")
                
            except requests.exceptions.RequestException as e:
                print(f"[HTTP ERROR] Категория '{category}': {e}")
                continue
            except Exception as e:
                print(f"[UNEXPECTED ERROR] Категория '{category}': {e}")
                continue

        # Убираем дубли ТОЛЬКО если список не пуст
        unique_products = {}
        if all_products:
            # Проверяем первый товар перед созданием словаря
            sample_item = all_products[0]
            if 'id' in sample_item:
                unique_products = {item['id']: item for item in all_products}
            else:
                print("[ERROR] Товары пришли без поля ID!")
        
        final_list = list(unique_products.values())
        
        print(f"[RESULT] Финальный размер списка после удаления дублей: {len(final_list)}")
        
        return {
            "products": final_list,
            "total": len(final_list)
        }

            
    def transform_data(self, raw_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        transformed_items = []
        products = raw_data.get("products", [])
        
        for item in products:
            transformed_items.append({
                "id": item.get("id"),
                "title": item.get("title"),
                "brand": item.get("brand"),
                "category": item.get("category"),
                "price": item.get("price"),
                "thumbnail": item.get("thumbnail")
            })
            
        return transformed_items


if __name__ == "__main__":
    loader_1 = DummyJSONModel()
    loader_2 = DummyJSONModel()
    
    print(f"Проверка синглтона: {loader_1 is loader_2}\n")
    
    target_categories = ["smartphones", "laptops"]
    raw_json = loader_1.get_data(target_categories)
    
    if raw_json:
        clean_data = loader_1.transform_data(raw_json)
        print(f"Всего найдено уникальных товаров: {len(clean_data)}")
        print("-" * 50)
        for product in clean_data[:5]: # Выведем 5 штук для наглядности
            print(f"[{product['id']}] {product['title']} ({product['brand']}) - ${product['price']}")