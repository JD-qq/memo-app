import sys
import os
import sqlite3
import tempfile
import shutil

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import MemoDatabase


def test_database():
    print("=" * 50)
    print("开始数据库测试")
    print("=" * 50)
    
    test_dir = tempfile.mkdtemp()
    db_path = os.path.join(test_dir, "test_memos.db")
    
    try:
        db = MemoDatabase(db_path)
        print("✓ 数据库初始化成功")
        
        assert os.path.exists(db_path), "数据库文件未创建"
        print("✓ 数据库文件创建成功")
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in cursor.fetchall()]
        conn.close()
        assert 'memos' in tables, "memos表未创建"
        assert 'categories' in tables, "categories表未创建"
        assert 'settings' in tables, "settings表未创建"
        print("✓ 所有数据表创建成功")
        
        memo_id = db.add_memo("测试标题1", "测试内容1", "工作", 1)
        assert memo_id > 0, "添加备忘录失败"
        print("✓ 添加备忘录成功")
        
        memo = db.get_memo_by_id(memo_id)
        assert memo is not None, "获取备忘录失败"
        assert memo['title'] == "测试标题1", "标题不匹配"
        assert memo['content'] == "测试内容1", "内容不匹配"
        assert memo['category'] == "工作", "分类不匹配"
        assert memo['priority'] == 1, "优先级不匹配"
        print("✓ 获取备忘录成功")
        
        db.update_memo(memo_id, title="更新后的标题", content="更新后的内容", priority=2)
        updated_memo = db.get_memo_by_id(memo_id)
        assert updated_memo['title'] == "更新后的标题", "更新标题失败"
        assert updated_memo['content'] == "更新后的内容", "更新内容失败"
        assert updated_memo['priority'] == 2, "更新优先级失败"
        print("✓ 更新备忘录成功")
        
        db.update_memo(memo_id, is_pinned=1)
        pinned_memo = db.get_memo_by_id(memo_id)
        assert pinned_memo['is_pinned'] == 1, "置顶失败"
        print("✓ 置顶功能正常")
        
        memo_id2 = db.add_memo("测试标题2", "测试内容2", "学习", 0)
        memo_id3 = db.add_memo("测试标题3", "测试内容3", "生活", 0)
        
        all_memos = db.get_all_memos()
        assert len(all_memos) >= 3, "获取所有备忘录失败"
        print("✓ 获取所有备忘录成功")
        
        work_memos = db.get_all_memos(category="工作")
        assert all(m['category'] == '工作' for m in work_memos), "分类筛选失败"
        print("✓ 分类筛选功能正常")
        
        search_memos = db.get_all_memos(search="更新后的标题")
        assert len(search_memos) > 0, "搜索功能失败"
        print("✓ 搜索功能正常")
        
        categories = db.get_categories()
        assert len(categories) > 0, "获取分类失败"
        print("✓ 获取分类成功")
        
        result = db.add_category("新分类", "#ff0000")
        assert result == True, "添加分类失败"
        print("✓ 添加分类成功")
        
        duplicate = db.add_category("新分类")
        assert duplicate == False, "重复分类检测失败"
        print("✓ 重复分类检测正常")
        
        db.delete_category("新分类")
        categories_after = db.get_categories()
        assert not any(c['name'] == '新分类' for c in categories_after), "删除分类失败"
        print("✓ 删除分类成功")
        
        db.update_category_color("工作", "#ff0000")
        categories_with_color = db.get_categories()
        work_cat = next(c for c in categories_with_color if c['name'] == '工作')
        assert work_cat['color'] == "#ff0000", "更新分类颜色失败"
        print("✓ 更新分类颜色成功")
        
        db.set_setting('test_key', 'test_value')
        value = db.get_setting('test_key')
        assert value == 'test_value', "设置功能失败"
        print("✓ 设置功能正常")
        
        bg_color = db.get_setting('bg_color')
        assert bg_color is not None, "默认背景颜色未设置"
        print("✓ 默认背景颜色设置正常")
        
        stats = db.get_stats()
        assert 'total' in stats, "统计信息缺失"
        assert 'pinned' in stats, "统计信息缺失"
        assert 'by_category' in stats, "统计信息缺失"
        print("✓ 统计功能正常")
        
        tables = db.get_all_tables()
        assert 'memos' in tables, "获取表列表失败"
        print("✓ 获取表列表成功")
        
        columns, rows = db.get_table_info('memos')
        assert len(columns) > 0, "获取表结构失败"
        assert len(rows) > 0, "获取表数据失败"
        print("✓ 获取表信息成功")
        
        success, results = db.execute_raw_sql("SELECT * FROM memos")
        assert success == True, "SQL执行失败"
        assert isinstance(results, list), "SQL结果类型错误"
        print("✓ SQL查询执行成功")
        
        success, results = db.execute_raw_sql("INVALID SQL")
        assert success == False, "无效SQL检测失败"
        print("✓ SQL错误处理正常")
        
        db.delete_memo(memo_id2)
        deleted = db.get_memo_by_id(memo_id2)
        assert deleted is None, "删除备忘录失败"
        print("✓ 删除备忘录成功")
        
        backup_path = os.path.join(test_dir, "backup.db")
        db.backup_database(backup_path)
        assert os.path.exists(backup_path), "备份失败"
        print("✓ 数据库备份成功")
        
        default_cat_result = db.delete_category("默认")
        assert default_cat_result == False, "默认分类不应被删除"
        print("✓ 默认分类保护正常")
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM categories")
        count = cursor.fetchone()[0]
        conn.close()
        assert count >= 4, "默认分类数量不足"
        print("✓ 默认分类初始化正常")
        
        print("\n" + "=" * 50)
        print("所有测试通过！✓")
        print("=" * 50)
        return True
        
    except AssertionError as e:
        print(f"\n✗ 测试失败: {e}")
        return False
    except Exception as e:
        print(f"\n✗ 测试异常: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        try:
            shutil.rmtree(test_dir, ignore_errors=True)
        except:
            pass


def test_import():
    print("\n" + "=" * 50)
    print("导入测试")
    print("=" * 50)
    
    try:
        import tkinter
        print("✓ tkinter 导入成功")
    except ImportError:
        print("✗ tkinter 导入失败")
        return False
    
    try:
        import customtkinter
        print("✓ customtkinter 导入成功")
    except ImportError:
        print("✗ customtkinter 导入失败，请运行: pip install customtkinter")
        return False
    
    try:
        from database import MemoDatabase
        print("✓ database 模块导入成功")
    except ImportError as e:
        print(f"✗ database 模块导入失败: {e}")
        return False
    
    return True


if __name__ == "__main__":
    print("开始测试备忘录应用程序...")
    
    import_ok = test_import()
    if import_ok:
        db_ok = test_database()
        if db_ok:
            print("\n✓ 所有测试通过！应用程序可以正常运行。")
            sys.exit(0)
        else:
            print("\n✗ 数据库测试失败")
            sys.exit(1)
    else:
        print("\n✗ 导入测试失败")
        sys.exit(1)
