from __future__ import annotations
from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_marshmallow import Marshmallow
from sqlalchemy.orm import DeclarativeBase, relationship, Mapped, mapped_column
from sqlalchemy import ForeignKey, Table, Column, String, Integer, select
from marshmallow import ValidationError
from typing import List, Optional
from dotenv import load_dotenv
import os


load_dotenv()

# initialize flask app
app = Flask(__name__)

# setting database configurations
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# creating base model

class Base(DeclarativeBase):
    pass


# initializing database and marshmallow
db = SQLAlchemy(model_class=Base)
db.init_app(app)
ma = Marshmallow(app)

# Association table

user_pet = Table(
    'user_pet',
    Base.metadata,
    Column('user_id', Integer, ForeignKey('user_account.id'), primary_key=True),
    Column('pet_id', Integer, ForeignKey('pets.id'), primary_key=True)
)


# Models
class User(Base):
    __tablename__ = "user_account"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(30), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(200))

    #One-to-Many relationship from this User to a List of Pet Objects
    pets: Mapped[List["Pet"]] = relationship("Pet", secondary=user_pet, back_populates="owners")

class Pet(Base):
    __tablename__ = "pets"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    animal: Mapped[str] = mapped_column(String(200), nullable=False)

    # One-to-Many relationship, One pet can be related to a List of Users
    owners: Mapped[List["User"]] = relationship("User", secondary=user_pet, back_populates="pets")

# Marshmellow schemas for serialization and validation
class UserSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = User

class PetSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = Pet

# initialize schemas
user_schema = UserSchema()
users_schema  = UserSchema(many=True) # serialize more than one object
pet_schema = PetSchema()
pets_schema = PetSchema(many=True)

@app.route('/users', methods = ['POST'])
def create_user():
    # validating
    try:
        user_data = user_schema.load(request.json)
    except ValidationError as e:
        return jsonify(e.messages), 400

    # creating a new user
    new_user = User(name=user_data['name'], email=user_data['email'])
    db.session.add(new_user)
    db.session.commit()

    # returning the created user
    return user_schema.jsonify(new_user), 201


# get all users route
@app.route('/users', methods = ['GET'])
def get_all_users():
    query = select(User)
    users = db.session.execute(query).scalars().all()
    return users_schema.jsonify(users), 200


# get user by id route
@app.route('/users/<int:id>', methods = ['GET'])
def get_user(id: int):
    query = select(User).where(User.id == id)
    user = db.session.execute(query).scalars().first()
    if user is None:
        return jsonify({'message': 'User not found'}), 404
    return user_schema.jsonify(user), 200

# update user by id
@app.route('/users/<int:id>', methods = ['PUT'])
def update_user(id: int):
    user = db.session.get(User, id)

    if not user:
        return jsonify({"message": "Invalid user id"}), 400

    try:
        user_data = user_schema.load(request.json)
    except ValidationError as e:
        return jsonify(e.messages), 400

    user.name = user_data['name']
    user.email = user_data['email']

    db.session.commit()
    return user_schema.jsonify(user), 200


@app.route('/users/<int:id>', methods=['DELETE'])
def delete_user(id):
    user = db.session.get(User, id)

    if not user:
        return jsonify({"message": "Invalid user id"}), 400

    db.session.delete(user)
    db.session.commit()
    return jsonify({"message": f"succefully deleted user {id}"}), 200


@app.route('/pets', methods=['POST'])
def create_pet():
    try:
        pet_data = pet_schema.load(request.json)
    except ValidationError as e:
        return jsonify(e.messages), 400

    new_pet = Pet(name=pet_data['name'], animal=pet_data['animal'])
    db.session.add(new_pet)
    db.session.commit()

    return pet_schema.jsonify(new_pet), 201

@app.route('/users/<int:user_id>/add_pet/<int:pet_id>', methods=['GET'])
def adopt_pet(user_id, pet_id):
    user = db.session.get(User, user_id)
    pet = db.session.get(Pet, pet_id)

    user.pets.append(pet)
    db.session.commit()
    return jsonify({"message": f"{user.name} adopted the {pet.animal}, {pet.name}!"}), 200



@app.route('/users/<int:user_id>/add_pets', methods=['POST'])
def add_pets(user_id):
    user = db.session.get(User, user_id)
    pet_data = request.json

    for id in pet_data['pet_ids']:
        pet = db.session.get(Pet, id)
        user.pets.append(pet)
        db.session.commit()

    return jsonify({"message": "All pets added!"}), 200





if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)