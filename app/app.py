# -*- coding: utf-8 -*-

from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from marshmallow import Schema, fields
from flask_migrate import Migrate
import os
from sqlalchemy.exc import IntegrityError
from slugify import slugify
from datetime import datetime, timezone
from urllib.parse import quote_plus
from sqlalchemy import text


app = Flask(__name__, template_folder="templates", static_folder="static")
basedir = os.path.abspath(os.path.dirname(__file__))

SHARED_STORAGE_PATH = os.getenv("SHARED_STORAGE_PATH", "./storage")

DB_URI = os.getenv("DB_URI")
if DB_URI:
    app.config["SQLALCHEMY_DATABASE_URI"] = DB_URI
else:
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + \
        os.path.join(basedir, "data.db")

default_sqlite_uri = f"sqlite:///{os.path.join(basedir, 'data.db')}"

# Example MySQL env variables (optional: set in your .env or deployment)
mysql_user = os.getenv("MYSQL_USERNAME", "root")
mysql_pass = os.getenv("MYSQL_PASSWORD", "")
mysql_host = os.getenv("MYSQL_HOST", "localhost")
mysql_port = os.getenv("MYSQL_PORT", "3306")
mysql_db = os.getenv("MYSQL_DATABASE", "")

# Build MySQL URI if database name is provided
mysql_uri = ""
if mysql_db:
    mysql_uri = (
        f"mysql+pymysql://{quote_plus(mysql_user)}:{quote_plus(mysql_pass)}"
        f"@{mysql_host}:{mysql_port}/{mysql_db}?charset=utf8mb4"
    )

# Use DB_URI env, else MySQL if configured, else SQLite
app.config["SQLALCHEMY_DATABASE_URI"] = (
    os.getenv("DB_URI") or mysql_uri or default_sqlite_uri
)

# TODO
# load_dotenv()
# DATABASE_URI = os.getenv("DATABASE_URI")
# app.config["SQLALCHEMY_DATABASE_URI"] = DATABASE_URI
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False  # Отключаем tracking
db = SQLAlchemy(app)
migrate = Migrate(app, db)


class User(db.Model):
    __tablename__ = 'user'

    id = db.Column(db.Integer, primary_key=True)
    telegram_id = db.Column(db.BigInteger, unique=True,
                            nullable=False, index=True)
    username = db.Column(db.String(255))
    first_name = db.Column(db.String(255))
    training_stage = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )


class Location(db.Model):
    __tablename__ = 'location'

    id = db.Column(db.Integer, primary_key=True)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    description = db.Column(db.Text, nullable=False)
    user_id = db.Column(
        db.Integer, db.ForeignKey("user.id"), nullable=False, index=True
    )
    user = db.relationship(
        "User", backref=db.backref("locations", lazy="select"))
    created_at = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Добавляем свойство для получения тегов
    @property
    def tags(self):
        """Получить все теги для этой локации"""
        return [lt.tag for lt in self.location_tags] if self.location_tags else []


class Group(db.Model):
    __tablename__ = 'group'

    id = db.Column(db.Integer, primary_key=True)
    group_link = db.Column(db.String(255), unique=True, nullable=False)
    title = db.Column(db.Text, nullable=False)
    admin_user_id = db.Column(
        db.Integer, db.ForeignKey("user.id"), nullable=False)
    admin_user = db.relationship(
        "User", backref=db.backref("admin_groups", lazy="select"))
    created_at = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    members = db.relationship(
        "UserGroup",
        back_populates="group_ref",
        cascade="all, delete-orphan",
        overlaps="users_in_group",
    )


class UserGroup(db.Model):
    __tablename__ = 'user_group'

    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey("group.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
    user = db.relationship("User", backref=db.backref("groups", lazy="select"))
    group_ref = db.relationship(
        "Group", back_populates="members", overlaps="users_in_group"
    )


class Tag(db.Model):
    __tablename__ = 'tag'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    color = db.Column(db.String(7), default="#1e90ff")  # Hex color code
    created_at = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )


class LocationTag(db.Model):
    __tablename__ = 'location_tag'

    id = db.Column(db.Integer, primary_key=True)
    location_id = db.Column(db.Integer, db.ForeignKey(
        "location.id", ondelete="CASCADE"), nullable=False)
    tag_id = db.Column(db.Integer, db.ForeignKey(
        "tag.id", ondelete="CASCADE"), nullable=False)
    created_at = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    location = db.relationship("Location", backref=db.backref(
        "location_tags", lazy="select", cascade="all, delete-orphan"))
    tag = db.relationship("Tag", backref=db.backref(
        "location_tags", lazy="select", cascade="all, delete-orphan"))


# Маршаллинг схем для сериализации/десериализации объектов
class UserSchema(Schema):
    id = fields.Int()
    telegram_id = fields.Int(required=True)
    username = fields.Str()
    first_name = fields.Str()
    training_stage = fields.Int()
    created_at = fields.DateTime()
    updated_at = fields.DateTime()


class TagSchema(Schema):
    id = fields.Int()
    name = fields.Str(required=True)
    color = fields.Str()
    created_at = fields.DateTime()
    updated_at = fields.DateTime()


class LocationSchema(Schema):
    id = fields.Int()
    latitude = fields.Float(required=True)
    longitude = fields.Float(required=True)
    description = fields.Str(required=True)
    user_id = fields.Int()
    created_at = fields.DateTime()
    updated_at = fields.DateTime()
    tags = fields.List(fields.Nested(TagSchema), dump_default=[])


class GroupSchema(Schema):
    id = fields.Int()
    group_link = fields.Str(required=True)
    title = fields.Str(required=True)
    admin_user_id = fields.Int()
    created_at = fields.DateTime()
    updated_at = fields.DateTime()


class UserGroupSchema(Schema):
    id = fields.Int()
    group_id = fields.Int()
    user_id = fields.Int()
    created_at = fields.DateTime()
    updated_at = fields.DateTime()


class LocationTagSchema(Schema):
    id = fields.Int()
    location_id = fields.Int()
    tag_id = fields.Int()
    created_at = fields.DateTime()


user_schema = UserSchema()
location_schema = LocationSchema()
group_schema = GroupSchema()
user_group_schema = UserGroupSchema()
tag_schema = TagSchema()
location_tag_schema = LocationTagSchema()


def generate_unique_group_code(title: str) -> str:
    base_slug = slugify(title)
    slug = base_slug
    counter = 1

    # Проверяем в базе, есть ли уже такая ссылка
    with get_session() as session:
        while session.query(Group).filter_by(group_link=slug).first() is not None:
            slug = f"{base_slug}-{counter}"
            counter += 1

    return slug


# Основные маршруты API


@app.route("/")
def index():
    return render_template("index.html")


@app.route('/images/<filename>')
def serve_image(filename):
    return send_from_directory(SHARED_STORAGE_PATH, filename)


# --------------------------
# ХЕЛПЕРЫ
# --------------------------
def error_response(message, status_code=400, details=None):
    response = {"status": "error", "message": message}
    if details:
        response["details"] = details
    return jsonify(response), status_code


def success_response(message, data=None, status_code=200):
    response = {"status": "success", "message": message}
    # if data:
    response["data"] = data
    return jsonify(response), status_code


def get_session():
    """Получить сессию базы данных для SQLAlchemy 2.0"""
    return db.session


# --------------------------
# USER ROUTES
# --------------------------
@app.route("/api/user/add", methods=["POST"])
def add_user():
    data = request.get_json()
    telegram_id = data.get("telegram_id")
    username = data.get("username")
    first_name = data.get("first_name")

    if not telegram_id:
        return error_response("Поле telegram_id обязательно.")

    with get_session() as session:
        user = session.query(User).filter_by(telegram_id=telegram_id).first()
        if user:
            return success_response(
                "Пользователь уже существует.", {
                    "training_stage": user.training_stage}, 201
            )

        try:
            new_user = User(
                telegram_id=telegram_id, username=username, first_name=first_name
            )
            session.add(new_user)
            session.commit()

            # Add user to global group
            add_user_to_global_group(new_user.id)

            return success_response(
                "Пользователь успешно добавлен.",
                {"training_stage": new_user.training_stage},
                200,
            )
        except IntegrityError as e:
            session.rollback()
            return error_response("Ошибка при создании пользователя.", 500, str(e))


def add_user_to_global_group(user_id):
    """
    Add a user to the global group
    """
    try:
        with get_session() as session:
            global_group = session.query(Group).filter_by(
                group_link="global").first()
            if global_group:
                # Check if user is already in the group
                existing_membership = session.query(UserGroup).filter_by(
                    group_id=global_group.id,
                    user_id=user_id
                ).first()

                if not existing_membership:
                    user_group = UserGroup(
                        group_id=global_group.id,
                        user_id=user_id
                    )
                    session.add(user_group)
                    session.commit()
                    print(f"User {user_id} added to global group")
            else:
                print("Global group not found")
    except Exception as e:
        print(f"Error adding user to global group: {e}")
        if 'session' in locals():
            session.rollback()


@app.route("/api/user/update_training_stage", methods=["POST"])
def update_training_stage():
    data = request.get_json()
    telegram_id = data.get("telegram_id")
    new_stage = data.get("new_training_stage")

    if not telegram_id or new_stage is None:
        return error_response("Обязательные поля: telegram_id и new_training_stage")

    with get_session() as session:
        user = session.query(User).filter_by(telegram_id=telegram_id).first()
        if not user:
            return error_response("Пользователь не найден", 404)

        try:
            user.training_stage = new_stage
            session.commit()
            return success_response(
                "Стадия обучения обновлена", {
                    "training_stage": user.training_stage}
            )
        except Exception as e:
            session.rollback()
            return error_response("Ошибка при обновлении стадии обучения", 500, str(e))


@app.route("/api/user/<int:telegram_id>/groups", methods=["GET"])
def get_user_groups(telegram_id):
    with get_session() as session:
        user = session.query(User).filter_by(telegram_id=telegram_id).first()
        if not user:
            return error_response("Пользователь не найден", 404)

        try:
            groups = (
                session.query(Group)
                .join(UserGroup, Group.id == UserGroup.group_id)
                .filter(UserGroup.user_id == user.id)
                .all()
            )
            return success_response(
                "Группы пользователя получены", group_schema.dump(
                    groups, many=True)
            )
        except Exception as e:
            return error_response("Ошибка при получении групп пользователя", 500, str(e))


@app.route("/api/group/<string:group_link>/join", methods=["POST"])
def join_group(group_link):
    data = request.get_json()
    telegram_id = data.get("telegram_id")

    if not telegram_id:
        return error_response("Требуется telegram_id пользователя")

    with get_session() as session:
        group = session.query(Group).filter_by(group_link=group_link).first()
        if not group:
            return error_response(f"Группа {group_link} не найдена", 404)

        user = session.query(User).filter_by(telegram_id=telegram_id).first()
        if not user:
            return error_response("Пользователь не найден", 404)

        if session.query(UserGroup).filter_by(group_id=group.id, user_id=user.id).first():
            return success_response("Пользователь уже в группе", 201)

        try:
            new_user_group = UserGroup(group_id=group.id, user_id=user.id)
            session.add(new_user_group)
            session.commit()
            return success_response(f"Пользователь добавлен в группу <b>{group.title}</b>")
        except Exception as e:
            session.rollback()
            return error_response("Ошибка при добавлении в группу", 500, str(e))


@app.route("/api/group/<int:group_id>/leave", methods=["DELETE"])
def leave_group(group_id):
    data = request.get_json()
    telegram_id = data.get("telegram_id")

    if not telegram_id:
        return error_response("Требуется telegram_id пользователя")

    with get_session() as session:
        user = session.query(User).filter_by(telegram_id=telegram_id).first()
        if not user:
            return error_response("Пользователь не найден", 404)

        user_group = session.query(UserGroup).filter_by(
            group_id=group_id, user_id=user.id).first()
        if not user_group:
            return error_response("Пользователь не состоит в группе", 404)

        try:
            session.delete(user_group)
            session.commit()
            return success_response("Вы покинули группу")
        except Exception as e:
            session.rollback()
            return error_response("Ошибка при выходе из группы", 500, str(e))


@app.route("/api/user/<string:telegram_id>/admin-groups", methods=["GET"])
def get_admin_groups(telegram_id):
    """
    Получение списка групп, где пользователь является администратором
    """
    if not telegram_id:
        return error_response("Требуется telegram_id пользователя")

    with get_session() as session:
        user = session.query(User).filter_by(telegram_id=telegram_id).first()
        if not user:
            return error_response("Пользователь не найден", 404)

        try:
            admin_groups = user.admin_groups
            return success_response(
                "Группы администратора получены", group_schema.dump(
                    admin_groups, many=True)
            )
        except Exception as e:
            return error_response("Ошибка при получении групп администратора", 500, str(e))


@app.route("/api/group/create", methods=["POST"])
def create_group():
    data = request.get_json()
    telegram_id = data.get("telegram_id")
    title = data.get("title")

    if not all([telegram_id, title]):
        return error_response("Отсутствуют обязательные поля: telegram_id и title")

    with get_session() as session:
        user = session.query(User).filter_by(telegram_id=telegram_id).first()
        if not user:
            return error_response("Пользователь не найден", 404)

        try:
            group_link = generate_unique_group_code(title)
            new_group = Group(group_link=group_link,
                              title=title, admin_user_id=user.id)
            session.add(new_group)
            session.commit()
            return success_response(
                f'Группа "{title}" создана успешно', {
                    "group_link": group_link}, 201
            )
        except Exception as e:
            session.rollback()
            return error_response("Ошибка при создании группы", 500, str(e))


@app.route("/api/group/<int:group_id>/delete", methods=["DELETE"])
def delete_group(group_id):
    data = request.get_json()
    telegram_id = data.get("telegram_id")

    if not telegram_id:
        return error_response("Требуется telegram_id администратора")

    with get_session() as session:
        user = session.query(User).filter_by(telegram_id=telegram_id).first()
        if not user:
            return error_response("Пользователь не найден", 404)

        group = session.query(Group).filter_by(
            id=group_id, admin_user_id=user.id).first()
        if not group:
            return error_response("Группа не найдена или у вас нет прав", 404)

        try:
            session.delete(group)
            session.commit()
            return success_response("Группа успешно удалена")
        except Exception as e:
            session.rollback()
            return error_response("Ошибка при удалении группы", 500, str(e))


@app.route("/api/location/add", methods=["POST"])
def add_location():
    data = request.get_json()
    if not data:
        return error_response("Отсутствуют данные в запросе")

    telegram_id = data.get("telegram_id")
    latitude = data.get("latitude")
    longitude = data.get("longitude")
    description = data.get("description")
    tag_ids = data.get("tag_ids", [])  # Новое поле для тегов

    app.logger.info(
        f"Adding location: telegram_id={telegram_id}, lat={latitude}, lng={longitude}, tags={tag_ids}")
    app.logger.info(f"Request data: {data}")

    if not all([telegram_id, latitude, longitude, description]):
        return error_response("Отсутствуют обязательные поля")

    try:
        latitude = float(latitude)
        longitude = float(longitude)
    except (TypeError, ValueError):
        return error_response("Неверный формат координат")

    with get_session() as session:
        user = session.query(User).filter_by(telegram_id=telegram_id).first()
        if not user:
            return error_response("Пользователь не найден", 404)

    # Проверяем, существуют ли теги
    if tag_ids and isinstance(tag_ids, list):
        try:
            # Преобразуем все ID в int
            tag_ids = [int(tid) for tid in tag_ids if tid is not None]
            existing_tags = session.query(
                Tag).filter(Tag.id.in_(tag_ids)).all()
            existing_tag_ids = [tag.id for tag in existing_tags]
            missing_tag_ids = [
                tid for tid in tag_ids if tid not in existing_tag_ids]
            if missing_tag_ids:
                app.logger.warning(f"Tags not found: {missing_tag_ids}")
                # Продолжаем без отсутствующих тегов
                tag_ids = existing_tag_ids
        except (ValueError, TypeError) as e:
            app.logger.error(f"Error processing tag IDs: {e}")
            tag_ids = []

    try:
        new_location = Location(
            latitude=latitude,
            longitude=longitude,
            description=description,
            user_id=user.id,
        )
        session.add(new_location)
        session.flush()  # Получаем ID локации

        # Добавляем теги к локации
        if tag_ids and isinstance(tag_ids, list):
            for tag_id in tag_ids:
                try:
                    # tag_id уже преобразован в int выше
                    # Проверяем, существует ли тег
                    tag = session.query(Tag).get(tag_id)
                    if tag:
                        location_tag = LocationTag(
                            location_id=new_location.id,
                            tag_id=tag_id
                        )
                        session.add(location_tag)
                        app.logger.info(
                            f"Added tag {tag.name} to location {new_location.id}")
                    else:
                        app.logger.warning(f"Tag with ID {tag_id} not found")
                except Exception as e:
                    app.logger.warning(f"Error adding tag {tag_id}: {e}")
                    continue

        session.commit()

        # Получаем обновленную локацию с тегами
        location_with_tags = session.query(Location).get(new_location.id)

        # Создаем расширенную схему для локации с тегами
        location_data = location_schema.dump(location_with_tags)

        # Добавляем информацию о тегах
        if location_with_tags.location_tags:
            tags_data = []
            for lt in location_with_tags.location_tags:
                tag_data = tag_schema.dump(lt.tag)
                tags_data.append(tag_data)
            location_data['tags'] = tags_data
        else:
            location_data['tags'] = []

        return success_response(
            "Локация добавлена", location_data, 201
        )
    except Exception as e:
        session.rollback()
        app.logger.error(f"Error adding location: {e}")
        return error_response("Ошибка при добавлении локации", 500, str(e))


@app.route("/api/user/<int:telegram_id>/locations", methods=["GET"])
def get_user_locations(telegram_id):
    """
    Получение списка локаций пользователя
    """
    with get_session() as session:
        try:
            user = session.query(User).filter_by(
                telegram_id=telegram_id).first()

            if not user:
                return error_response("Пользователь не найден", 404)

            locations = user.locations
            return success_response(
                "Локации пользователя получены", location_schema.dump(
                    locations, many=True)
            )

        except Exception as e:
            return error_response("Ошибка при получении локаций", 500, str(e))


@app.route("/api/location/<int:location_id>/delete", methods=["DELETE"])
def delete_location(location_id):
    data = request.get_json()
    telegram_id = data.get("telegram_id")

    if not telegram_id:
        return error_response("Требуется telegram_id пользователя")

    with get_session() as session:
        user = session.query(User).filter_by(telegram_id=telegram_id).first()
        if not user:
            return error_response("Пользователь не найден", 404)

        location = session.query(Location).filter_by(
            id=location_id, user_id=user.id).first()
        if not location:
            return success_response(
                "Локация не найдена (она может быть уже удалена или не принадлежит вам)", 203
            )

        try:
            session.delete(location)
            session.commit()
            return success_response(f"Локация {location_id} успешно удалена")
        except Exception as e:
            session.rollback()
            return error_response("Ошибка при удалении локации", 500, str(e))


# --------------------------
# UTILITY ROUTES
# --------------------------


@app.route("/api/invite/<string:invite_code>/check", methods=["GET"])
def check_invite_code(invite_code):
    with get_session() as session:
        group = session.query(Group).filter_by(group_link=invite_code).first()
        if not group:
            return success_response("Код приглашения недействителен", {"valid": False})

        return success_response(
            "Код приглашения действителен",
            {"group_id": group.id, "group_title": group.title, "valid": True},
        )


@app.route("/api/all-map-data", methods=["GET"])
def all_map_data():
    # Get user filter from query parameter - support multiple user IDs
    user_ids = request.args.getlist('user_id')
    # Get group filter from query parameter - support multiple group IDs
    group_ids = request.args.getlist('group_id')
    # Get tag filter from query parameter - support multiple tag IDs
    tag_ids = request.args.getlist('tag_id')

    with get_session() as session:
        if user_ids or group_ids or tag_ids:
            try:
                # Build base query
                query = session.query(Location)

                # Apply user filter
                if user_ids:
                    user_id_list = [int(uid) for uid in user_ids]
                    query = query.join(User).filter(
                        User.telegram_id.in_(user_id_list))

                # Apply group filter
                if group_ids:
                    group_id_list = [int(gid) for gid in group_ids]
                    if user_ids:
                        # If both user and group filters are active, we need to handle this carefully
                        # For now, we'll prioritize user filter over group filter
                        pass
                    else:
                        # Get users from specified groups
                        group_users = session.query(UserGroup.user_id).filter(
                            UserGroup.group_id.in_(group_id_list)
                        ).all()
                        group_user_ids = [ug.user_id for ug in group_users]
                        query = query.join(User).filter(
                            User.id.in_(group_user_ids))

                # Apply tag filter
                if tag_ids:
                    tag_id_list = [int(tid) for tid in tag_ids]
                    query = query.join(LocationTag).filter(
                        LocationTag.tag_id.in_(tag_id_list))

                locations = query.all()

            except (ValueError, TypeError) as e:
                # If there's an error parsing IDs, return all locations
                print(f"Error parsing filter IDs: {e}")
                locations = session.query(Location).all()
        else:
            # Get all locations
            locations = session.query(Location).all()

    result = []
    # TODO
    # т.к. логин (юзернейм может быть скрыт, то на карте нужно вывести хотябы имя, или так и написать "тебя не смогут написать...")
    # и проверку желательно на старте сделать, если у пользователя скрыт юзер нейм, то предупредить его, что написать ему не смогут,
    # предложить что-то еще

    for loc in locations:
        # Get tags for this location
        location_tags = []
        for lt in loc.location_tags:
            location_tags.append({
                "id": lt.tag.id,
                "name": lt.tag.name,
                "color": lt.tag.color
            })

        result.append(
            {
                "latitude": loc.latitude,
                "longitude": loc.longitude,
                "description": loc.description,
                "first_name": loc.user.first_name,
                "username": loc.user.username,
                "user_id": loc.user.telegram_id,
                "tags": location_tags
            }
        )

    return jsonify({"locations": result}), 200


@app.route("/api/users", methods=["GET"])
def get_users():
    """
    Get all users for the filter dropdown
    """
    with get_session() as session:
        try:
            users = session.query(User).all()
            user_list = []

            for user in users:
                user_list.append({
                    "id": user.telegram_id,
                    "first_name": user.first_name,
                    "username": user.username
                })

            return success_response("Users retrieved successfully", user_list)
        except Exception as e:
            return error_response("Error retrieving users", 500, str(e))


@app.route("/api/group/global/users", methods=["GET"])
def get_global_group_users():
    """
    Get all users from the global group
    """
    with get_session() as session:
        try:
            global_group = session.query(Group).filter_by(
                group_link="global").first()
            if not global_group:
                return error_response("Global group not found", 404)

            # Get all users in the global group
            user_groups = session.query(UserGroup).filter_by(
                group_id=global_group.id).all()
            user_ids = [ug.user_id for ug in user_groups]

            users = session.query(User).filter(User.id.in_(user_ids)).all()
            user_list = []

            for user in users:
                user_list.append({
                    "id": user.telegram_id,
                    "first_name": user.first_name,
                    "username": user.username
                })

            return success_response("Global group users retrieved successfully", user_list)
        except Exception as e:
            return error_response("Error retrieving global group users", 500, str(e))


@app.route("/api/groups", methods=["GET"])
def get_groups():
    """
    Get all groups for the group filter
    """
    try:
        groups = session.query(Group).all()
        group_list = []

        for group in groups:
            # Count members in each group
            member_count = session.query(UserGroup).filter_by(
                group_id=group.id).count()

            group_list.append({
                "id": group.id,
                "title": group.title,
                "group_link": group.group_link,
                "member_count": member_count
            })

        return success_response("Groups retrieved successfully", group_list)
    except Exception as e:
        return error_response("Error retrieving groups", 500, str(e))


@app.route("/api/tags", methods=["GET"])
def get_tags():
    """
    Get all tags for the tag filter
    """
    try:
        tags = session.query(Tag).all()
        tag_list = []

        for tag in tags:
            # Count locations with this tag
            location_count = session.query(
                LocationTag).filter_by(tag_id=tag.id).count()

            tag_list.append({
                "id": tag.id,
                "name": tag.name,
                "color": tag.color,
                "location_count": location_count
            })

        return success_response("Tags retrieved successfully", tag_list)
    except Exception as e:
        return error_response("Error retrieving tags", 500, str(e))


@app.before_first_request
def create_tables():
    db.create_all()

    # Ensure global group exists and all users are in it
    ensure_global_group_exists()
    ensure_default_tags_exist()


def ensure_global_group_exists():
    """
    Create global group if it doesn't exist and add all users to it
    """
    try:
        print("Ensuring global group exists...")

        # Check if global group exists
        global_group = session.query(Group).filter_by(
            group_link="global").first()

        if not global_group:
            # Create global group with a default admin (first user or system user)
            first_user = session.query(User).first()
            if first_user:
                global_group = Group(
                    group_link="global",
                    title="Global",
                    admin_user_id=first_user.id
                )
                session.add(global_group)
                session.commit()
                print(
                    f"Global group created successfully with admin user {first_user.telegram_id}")
            else:
                print("No users found to create global group")
                return
        else:
            print(f"Global group already exists (ID: {global_group.id})")

        # Add all users to global group if they're not already in it
        all_users = session.query(User).all()
        existing_members = session.query(UserGroup).filter_by(
            group_id=global_group.id).all()
        existing_user_ids = [member.user_id for member in existing_members]

        users_to_add = [
            user for user in all_users if user.id not in existing_user_ids]

        if users_to_add:
            for user in users_to_add:
                user_group = UserGroup(
                    group_id=global_group.id,
                    user_id=user.id
                )
                session.add(user_group)

            session.commit()
            print(f"Added {len(users_to_add)} users to global group")
        else:
            print("All users are already in the global group")

        # Final status
        total_members = session.query(UserGroup).filter_by(
            group_id=global_group.id).count()
        print(f"Global group now has {total_members} members")

    except Exception as e:
        print(f"Error ensuring global group exists: {e}")
        session.rollback()


def ensure_default_tags_exist():
    """
    Create default tags if they don't exist
    """
    try:
        print("Ensuring default tags exist...")

        default_tags = [
            {"name": "Ресторан", "color": "#ff5722"},
            {"name": "Кафе", "color": "#ff9800"},
            {"name": "Парк", "color": "#4caf50"},
            {"name": "Музей", "color": "#9c27b0"},
            {"name": "Торговый центр", "color": "#2196f3"},
            {"name": "Спорт", "color": "#f44336"},
            {"name": "Культура", "color": "#e91e63"},
            {"name": "Природа", "color": "#8bc34a"}
        ]

        created_tags = 0
        for tag_data in default_tags:
            existing_tag = session.query(Tag).filter_by(
                name=tag_data["name"]).first()
            if not existing_tag:
                new_tag = Tag(
                    name=tag_data["name"],
                    color=tag_data["color"]
                )
                session.add(new_tag)
                created_tags += 1

        if created_tags > 0:
            session.commit()
            print(f"Created {created_tags} default tags")
        else:
            print("All default tags already exist")

    except Exception as e:
        print(f"Error ensuring default tags exist: {e}")
        session.rollback()


if __name__ == "__main__":
    # with app.app_context():
    #     db.create_all()  # Создает таблицы в базе данных перед запуском сервера
    app.run(debug=True, use_reloader=False)
