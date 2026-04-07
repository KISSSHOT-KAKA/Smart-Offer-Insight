from sqlalchemy import create_engine
engine = create_engine('postgresql://postgres:123456@localhost:5432/offer_system')
engine.connect() # 强行推门，谁拦着就让谁报错