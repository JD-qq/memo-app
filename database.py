import sqlite3
import os
import gc
from datetime import datetime
from threading import Lock
from functools import lru_cache


class MemoDatabase:
    _instance = None
    _lock = Lock()
    
    def __new__(cls, db_path="memos.db"):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialized = False
            return cls._instance
    
    def __init__(self, db_path="memos.db"):
        if self._initialized:
            return
        self.db_path = db_path
        self._conn = None
        self._cursor = None
        self._cache = {}
        self._cache_timeout = 30
        self._last_cache_clear = datetime.now()
        self._init_connection()
        self._init_db()
        self._initialized = True
        
    def _init_connection(self):
        if self._conn is None:
            self._conn = sqlite3.connect(
                self.db_path, 
                check_same_thread=False,
                isolation_level=None
            )
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute("PRAGMA synchronous=NORMAL")
            self._conn.execute("PRAGMA cache_size=-8000")
            self._conn.execute("PRAGMA temp_store=MEMORY")
            self._conn.execute("PRAGMA mmap_size=268435456")
            self._cursor = self._conn.cursor()
            
    def _clear_cache_if_needed(self):
        now = datetime.now()
        if (now - self._last_cache_clear).seconds > self._cache_timeout:
            self._cache.clear()
            self._last_cache_clear = now
            
    def _invalidate_cache(self, key=None):
        if key:
            self._cache.pop(key, None)
        else:
            self._cache.clear()

    def _init_db(self):
        self._cursor.executescript("""
            CREATE TABLE IF NOT EXISTS memos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT,
                category TEXT DEFAULT '默认',
                priority INTEGER DEFAULT 0,
                is_pinned INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                color TEXT DEFAULT '#6366f1'
            );
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT
            );
        """)
        
        default_categories = [
            ('默认', '#6366f1'),
            ('工作', '#ef4444'),
            ('学习', '#10b981'),
            ('生活', '#f59e0b'),
            ('重要', '#ec4899')
        ]
        self._cursor.executemany(
            "INSERT OR IGNORE INTO categories (name, color) VALUES (?, ?)",
            default_categories
        )
        self._cursor.execute(
            "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
            ('bg_color', '#1a1a2e')
        )
        self._conn.commit()

    def add_memo(self, title, content="", category="默认", priority=0):
        self._cursor.execute(
            "INSERT INTO memos (title, content, category, priority) VALUES (?, ?, ?, ?)",
            (title, content, category, priority)
        )
        self._conn.commit()
        self._invalidate_cache('all_memos')
        return self._cursor.lastrowid

    def update_memo(self, memo_id, title=None, content=None, category=None, priority=None, is_pinned=None):
        updates = []
        params = []
        if title is not None:
            updates.append("title = ?")
            params.append(title)
        if content is not None:
            updates.append("content = ?")
            params.append(content)
        if category is not None:
            updates.append("category = ?")
            params.append(category)
        if priority is not None:
            updates.append("priority = ?")
            params.append(priority)
        if is_pinned is not None:
            updates.append("is_pinned = ?")
            params.append(is_pinned)
        updates.append("updated_at = CURRENT_TIMESTAMP")
        params.append(memo_id)
        sql = f"UPDATE memos SET {', '.join(updates)} WHERE id = ?"
        self._cursor.execute(sql, params)
        self._conn.commit()
        self._invalidate_cache()

    def delete_memo(self, memo_id):
        self._cursor.execute("DELETE FROM memos WHERE id = ?", (memo_id,))
        self._conn.commit()
        self._invalidate_cache()

    def get_all_memos(self, category=None, search=None):
        cache_key = f"memos_{category}_{search}"
        self._clear_cache_if_needed()
        
        if cache_key in self._cache:
            return self._cache[cache_key]
            
        sql = "SELECT * FROM memos WHERE 1=1"
        params = []
        if category and category != "全部":
            sql += " AND category = ?"
            params.append(category)
        if search:
            sql += " AND (title LIKE ? OR content LIKE ?)"
            params.extend([f"%{search}%", f"%{search}%"])
        sql += " ORDER BY is_pinned DESC, priority DESC, updated_at DESC"
        self._cursor.execute(sql, params)
        memos = [dict(row) for row in self._cursor.fetchall()]
        self._cache[cache_key] = memos
        return memos

    def get_memo_by_id(self, memo_id):
        cache_key = f"memo_{memo_id}"
        if cache_key in self._cache:
            return self._cache[cache_key]
            
        self._cursor.execute("SELECT * FROM memos WHERE id = ?", (memo_id,))
        row = self._cursor.fetchone()
        result = dict(row) if row else None
        if result:
            self._cache[cache_key] = result
        return result

    def get_categories(self):
        if 'categories' in self._cache:
            return self._cache['categories']
            
        self._cursor.execute("SELECT * FROM categories ORDER BY id")
        categories = [dict(row) for row in self._cursor.fetchall()]
        self._cache['categories'] = categories
        return categories

    def add_category(self, name, color="#6366f1"):
        try:
            self._cursor.execute("INSERT INTO categories (name, color) VALUES (?, ?)", (name, color))
            self._conn.commit()
            self._invalidate_cache('categories')
            return True
        except sqlite3.IntegrityError:
            return False

    def delete_category(self, name):
        if name == "默认":
            return False
        self._cursor.execute("UPDATE memos SET category = '默认' WHERE category = ?", (name,))
        self._cursor.execute("DELETE FROM categories WHERE name = ?", (name,))
        self._conn.commit()
        self._invalidate_cache()
        return True

    def update_category_color(self, name, color):
        self._cursor.execute("UPDATE categories SET color = ? WHERE name = ?", (color, name))
        self._conn.commit()
        self._invalidate_cache('categories')

    def get_setting(self, key):
        cache_key = f"setting_{key}"
        if cache_key in self._cache:
            return self._cache[cache_key]
            
        self._cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
        row = self._cursor.fetchone()
        result = row['value'] if row else None
        if result:
            self._cache[cache_key] = result
        return result

    def set_setting(self, key, value):
        self._cursor.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
            (key, value)
        )
        self._conn.commit()
        self._cache[f"setting_{key}"] = value

    def get_stats(self):
        if 'stats' in self._cache:
            return self._cache['stats']
            
        stats = {}
        self._cursor.execute("SELECT COUNT(*) FROM memos")
        stats['total'] = self._cursor.fetchone()[0]
        self._cursor.execute("SELECT COUNT(*) FROM memos WHERE is_pinned = 1")
        stats['pinned'] = self._cursor.fetchone()[0]
        self._cursor.execute("SELECT category, COUNT(*) FROM memos GROUP BY category")
        stats['by_category'] = {row[0]: row[1] for row in self._cursor.fetchall()}
        self._cursor.execute("SELECT COUNT(*) FROM categories")
        stats['categories'] = self._cursor.fetchone()[0]
        self._cache['stats'] = stats
        return stats

    def execute_raw_sql(self, sql):
        try:
            self._cursor.execute(sql)
            if sql.strip().upper().startswith("SELECT"):
                results = [dict(row) for row in self._cursor.fetchall()]
                return True, results
            else:
                self._conn.commit()
                self._invalidate_cache()
                return True, []
        except Exception as e:
            return False, str(e)

    def get_all_tables(self):
        if 'tables' in self._cache:
            return self._cache['tables']
            
        self._cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
        tables = [row[0] for row in self._cursor.fetchall()]
        self._cache['tables'] = tables
        return tables

    def get_table_info(self, table_name):
        self._cursor.execute(f"PRAGMA table_info('{table_name}')")
        columns = [dict(row) for row in self._cursor.fetchall()]
        self._cursor.execute(f"SELECT * FROM '{table_name}'")
        rows = [dict(row) for row in self._cursor.fetchall()]
        return columns, rows

    def backup_database(self, backup_path):
        import shutil
        shutil.copy2(self.db_path, backup_path)

    def close(self):
        if self._conn:
            self._conn.close()
            self._conn = None
            self._cursor = None
            self._cache.clear()
            
    def __del__(self):
        self.close()
