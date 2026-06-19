import MySQLdb


def get_db_connection():
    return MySQLdb.connect(
        host="localhost",
        user="root",        # change if you use different MySQL username
        passwd="2005",          # your MySQL password
        db="steganography_db",
        charset='utf8mb4',
        
    )
