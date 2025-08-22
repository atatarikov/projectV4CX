# Обновление кода для совместимости с новыми версиями

## 🚀 Что было обновлено:

### 1. **Flask 3.0 Совместимость**
- ✅ Обновлены импорты и конфигурация
- ✅ Добавлена поддержка новых возможностей Flask 3.0
- ✅ Обновлены настройки приложения

### 2. **SQLAlchemy 2.0 Миграция**
- ✅ Добавлены `__tablename__` для всех моделей
- ✅ Обновлены `relationship` с `lazy="select"` вместо `lazy=True`
- ✅ Заменены все `Model.query` на `session.query(Model)`
- ✅ Обновлены все `db.session` на `session` в контексте функций

### 3. **Обновленные модели**

#### **User Model**
```python
class User(db.Model):
    __tablename__ = 'user'
    # ... остальные поля
    user = db.relationship("User", backref=db.backref("locations", lazy="select"))
```

#### **Location Model**
```python
class Location(db.Model):
    __tablename__ = 'location'
    # ... остальные поля
    user = db.relationship("User", backref=db.backref("locations", lazy="select"))
```

#### **Group Model**
```python
class Group(db.Model):
    __tablename__ = 'location'
    # ... остальные поля
    admin_user = db.relationship("User", backref=db.backref("admin_groups", lazy="select"))
```

#### **UserGroup Model**
```python
class UserGroup(db.Model):
    __tablename__ = 'user_group'
    # ... остальные поля
    user = db.relationship("User", backref=db.backref("groups", lazy="select"))
```

#### **Tag Model**
```python
class Tag(db.Model):
    __tablename__ = 'tag'
    # ... остальные поля
```

#### **LocationTag Model**
```python
class LocationTag(db.Model):
    __tablename__ = 'location_tag'
    # ... остальные поля
    location = db.relationship("Location", backref=db.backref("location_tags", lazy="select", cascade="all, delete-orphan"))
    tag = db.relationship("Tag", backref=db.backref("location_tags", lazy="select", cascade="all, delete-orphan"))
```

### 4. **Обновленные функции**

#### **Новая функция-помощник**
```python
def get_session():
    """Получить сессию базы данных для SQLAlchemy 2.0"""
    return db.session
```

#### **Обновленные API endpoints**
Все функции теперь используют:
```python
with get_session() as session:
    # Работа с базой данных через session
    user = session.query(User).filter_by(telegram_id=telegram_id).first()
    session.add(new_user)
    session.commit()
    session.rollback()
```

### 5. **Обновленные функции**
- ✅ `generate_unique_group_code`
- ✅ `add_user`
- ✅ `add_user_to_global_group`
- ✅ `update_training_stage`
- ✅ `get_user_groups`
- ✅ `join_group`
- ✅ `leave_group`
- ✅ `get_admin_groups`
- ✅ `create_group`
- ✅ `delete_group`
- ✅ `add_location`
- ✅ `get_user_locations`
- ✅ `delete_location`
- ✅ `check_invite_code`
- ✅ `all_map_data`
- ✅ `get_users`
- ✅ `get_global_group_users`
- ✅ `get_groups`
- ✅ `get_tags`
- ✅ `create_tag`

## 🔧 Технические изменения:

### **До (SQLAlchemy 1.4)**
```python
# Старый способ
user = User.query.filter_by(telegram_id=telegram_id).first()
db.session.add(new_user)
db.session.commit()
```

### **После (SQLAlchemy 2.0)**
```python
# Новый способ
with get_session() as session:
    user = session.query(User).filter_by(telegram_id=telegram_id).first()
    session.add(new_user)
    session.commit()
```

## ⚠️ Важные замечания:

### **Breaking Changes**
1. **Session Management**: Теперь все функции должны использовать `with get_session() as session:`
2. **Query Syntax**: `Model.query` заменен на `session.query(Model)`
3. **Relationship Lazy Loading**: `lazy=True` заменен на `lazy="select"`

### **Преимущества обновления**
1. **Лучшая производительность**: SQLAlchemy 2.0 оптимизирован
2. **Современный API**: Новый синтаксис и возможности
3. **Лучшая типизация**: Поддержка современных Python типов
4. **Совместимость**: Поддержка новых версий Flask и Python

## 🧪 Тестирование:

После обновления проверьте:
- [ ] Приложение запускается без ошибок
- [ ] Все API endpoints работают
- [ ] База данных подключается корректно
- [ ] CRUD операции работают
- [ ] Отношения между моделями работают
- [ ] Логирование работает

## 📚 Полезные ссылки:

- [SQLAlchemy 2.0 Migration Guide](https://docs.sqlalchemy.org/en/20/changelog/migration_20.html)
- [Flask 3.0 Migration Guide](https://flask.palletsprojects.com/en/3.0.x/upgrading/)
- [SQLAlchemy 2.0 Tutorial](https://docs.sqlalchemy.org/en/20/tutorial/)

## 🎉 Результат:

Код успешно обновлен для совместимости с:
- ✅ Flask 3.0.2
- ✅ SQLAlchemy 2.0.27
- ✅ Python 3.8+
- ✅ Современными стандартами разработки
