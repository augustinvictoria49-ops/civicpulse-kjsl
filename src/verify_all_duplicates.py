
import duckdb
import run_pipeline as pipeline

connection = duckdb.connect(str(pipeline.DB_PATH))

duplicates = connection.execute("""
    SELECT complaint_id, COUNT(*) AS occurrences
    FROM complaints
    GROUP BY complaint_id
    HAVING COUNT(*) > 1
""").fetchall()

print("FINAL DUPLICATE CHECK")
print("Duplicate complaint numbers:", len(duplicates))

if duplicates:
    print("Duplicates found:")
    print(duplicates[:10])
else:
    print("SUCCESS: No duplicate complaint numbers found.")

connection.close()
