from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import json
db=SQLAlchemy()
class User(db.Model):
    id=db.Column(db.Integer,primary_key=True); name=db.Column(db.String(100),nullable=False); email=db.Column(db.String(200),unique=True,nullable=False); password_hash=db.Column(db.String(300),nullable=False)
class Analysis(db.Model):
    id=db.Column(db.String(32),primary_key=True); user_id=db.Column(db.Integer,db.ForeignKey('user.id'),nullable=False); filename=db.Column(db.String(255),nullable=False); created_at=db.Column(db.DateTime,default=datetime.utcnow,nullable=False); metadata_json=db.Column('metadata',db.Text,default='{}'); areas_json=db.Column('areas',db.Text,default='{}'); indices_json=db.Column('indices',db.Text,default='{}'); raster_path=db.Column(db.Text,nullable=False)
    @property
    def areas(self): return json.loads(self.areas_json or '{}')
    @areas.setter
    def areas(self,v): self.areas_json=json.dumps(v)
    @property
    def indices(self): return json.loads(self.indices_json or '{}')
    @indices.setter
    def indices(self,v): self.indices_json=json.dumps(v)
