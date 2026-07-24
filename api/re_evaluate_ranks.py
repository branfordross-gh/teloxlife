import database, models, telox_logic

def run():
    db = database.SessionLocal()
    try:
        members = db.query(models.Member).all()
        updated_count = 0
        print("Starting retroactive member rank re-evaluation...")
        for m in members:
            old_rank = m.rank
            new_rank = telox_logic.check_and_update_rank(m, db)
            if old_rank != new_rank:
                print(f"  Rank changed for {m.email}: {old_rank} -> {new_rank} | Personal: \${m.accumulated_sales} | Left: \${m.left_leg_volume} | Right: \${m.right_leg_volume}")
                updated_count += 1
        db.commit()
        print(f"Successfully completed rank re-evaluation! Total ranks updated in DB: {updated_count}")
    except Exception as e:
        db.rollback()
        print(f"Error during rank re-evaluation: {e}")
        raise e
    finally:
        db.close()

if __name__ == '__main__':
    run()
