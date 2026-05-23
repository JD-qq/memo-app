import tkinter as tk
from tkinter import ttk, messagebox, colorchooser
import customtkinter as ctk
from database import MemoDatabase
from datetime import datetime
import gc


class FontCache:
    _fonts = {}
    
    @classmethod
    def get(cls, size=12, weight="normal", family=None):
        key = (size, weight, family)
        if key not in cls._fonts:
            cls._fonts[key] = ctk.CTkFont(size=size, weight=weight, family=family)
        return cls._fonts[key]


class MemoApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.db = MemoDatabase()
        self.current_memo_id = None
        self.bg_color = self.db.get_setting('bg_color') or '#1a1a2e'
        
        self.title("备忘录 - Memo")
        self.geometry("1200x750")
        self.minsize(1000, 600)
        
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        self.configure(fg_color=self.bg_color)
        
        self.colors = {
            'bg_dark': self.bg_color,
            'bg_card': '#16213e',
            'bg_sidebar': '#0f3460',
            'accent': '#e94560',
            'accent_hover': '#ff6b6b',
            'text': '#f8f9fa',
            'text_dim': '#adb5bd',
            'success': '#51cf66',
            'warning': '#ffd43b',
            'border': '#2d3436',
            'input_bg': '#1a1a2e'
        }
        
        self._categories_cache = None
        self._memo_cards = []
        self._setup_styles()
        self.setup_ui()
        self.load_memos()
        
    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use('default')
        style.configure("Custom.Treeview",
                       background=self.colors['bg_dark'],
                       foreground=self.colors['text'],
                       fieldbackground=self.colors['bg_dark'],
                       borderwidth=0,
                       font=('微软雅黑', 10))
        style.configure("Custom.Treeview.Heading",
                       background=self.colors['bg_sidebar'],
                       foreground=self.colors['text'],
                       font=('微软雅黑', 10, 'bold'))
        style.map('Custom.Treeview', background=[('selected', self.colors['accent'])])
        
    def setup_ui(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        self.create_sidebar()
        self.create_main_content()
        
    def create_sidebar(self):
        sidebar = ctk.CTkFrame(
            self, 
            width=260, 
            corner_radius=0,
            fg_color=self.colors['bg_sidebar']
        )
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        
        title_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        title_frame.pack(fill="x", padx=20, pady=(25, 20))
        
        ctk.CTkLabel(
            title_frame,
            text="备忘录",
            font=FontCache.get(24, "bold"),
            text_color=self.colors['accent']
        ).pack(anchor="w")
        
        ctk.CTkLabel(
            title_frame,
            text="记录你的每一个想法",
            font=FontCache.get(12),
            text_color=self.colors['text_dim']
        ).pack(anchor="w", pady=(2, 0))
        
        ctk.CTkButton(
            sidebar,
            text="+ 新建备忘录",
            font=FontCache.get(14, "bold"),
            fg_color=self.colors['accent'],
            hover_color=self.colors['accent_hover'],
            height=42,
            corner_radius=10,
            command=self.new_memo
        ).pack(fill="x", padx=20, pady=(20, 15))
        
        search_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        search_frame.pack(fill="x", padx=20, pady=(0, 15))
        
        self.search_var = tk.StringVar()
        self._search_after_id = None
        self.search_var.trace_add("write", self._on_search_change)
        search_entry = ctk.CTkEntry(
            search_frame,
            placeholder_text="搜索备忘录...",
            textvariable=self.search_var,
            height=36,
            corner_radius=8,
            fg_color=self.colors['input_bg'],
            border_color=self.colors['border']
        )
        search_entry.pack(fill="x")
        
        ctk.CTkLabel(
            sidebar,
            text="分类",
            font=FontCache.get(11, "bold"),
            text_color=self.colors['text_dim']
        ).pack(anchor="w", padx=20, pady=(10, 5))
        
        self.category_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        self.category_frame.pack(fill="x", padx=10)
        
        self.selected_category = tk.StringVar(value="全部")
        self.load_categories()
        
        btn_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=(15, 5))
        
        ctk.CTkButton(
            btn_frame,
            text="设置",
            font=FontCache.get(12),
            fg_color="transparent",
            hover_color=self.colors['bg_card'],
            anchor="w",
            height=32,
            command=self.open_settings
        ).pack(fill="x")
        
        ctk.CTkButton(
            btn_frame,
            text="数据库管理",
            font=FontCache.get(12),
            fg_color="transparent",
            hover_color=self.colors['bg_card'],
            anchor="w",
            height=32,
            command=self.open_db_manager
        ).pack(fill="x")
        
        self.stats_label = ctk.CTkLabel(
            sidebar,
            text="",
            font=FontCache.get(11),
            text_color=self.colors['text_dim']
        )
        self.stats_label.pack(side="bottom", pady=(0, 20))
        self._update_stats()
        
    def _on_search_change(self, *args):
        if self._search_after_id:
            self.after_cancel(self._search_after_id)
        self._search_after_id = self.after(300, self.load_memos)
        
    def _update_stats(self):
        stats = self.db.get_stats()
        self.stats_label.configure(text=f"共 {stats['total']} 条备忘录")
        
    def load_categories(self):
        for widget in self.category_frame.winfo_children():
            widget.destroy()
        
        self._categories_cache = self.db.get_categories()
        categories = ["全部"] + [c['name'] for c in self._categories_cache]
        
        for cat in categories:
            is_selected = self.selected_category.get() == cat
            btn = ctk.CTkButton(
                self.category_frame,
                text=cat,
                font=FontCache.get(12),
                fg_color=self.colors['accent'] if is_selected else "transparent",
                hover_color=self.colors['bg_card'],
                anchor="w",
                height=30,
                corner_radius=6,
                command=lambda c=cat: self.select_category(c)
            )
            btn.pack(fill="x", padx=10, pady=1)
            
    def select_category(self, category):
        self.selected_category.set(category)
        self.load_categories()
        self.load_memos()
        
    def create_main_content(self):
        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        main_frame.grid_columnconfigure(0, weight=1)
        main_frame.grid_rowconfigure(1, weight=1)
        
        header_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        
        self.category_label = ctk.CTkLabel(
            header_frame,
            text="全部备忘录",
            font=FontCache.get(20, "bold"),
            text_color=self.colors['text']
        )
        self.category_label.pack(side="left")
        
        sort_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        sort_frame.pack(side="right")
        
        ctk.CTkButton(
            sort_frame,
            text="背景颜色",
            font=FontCache.get(11),
            fg_color=self.colors['bg_card'],
            hover_color=self.colors['accent'],
            height=30,
            corner_radius=6,
            command=self.change_bg_color
        ).pack(side="left", padx=5)
        
        self.memo_list_frame = ctk.CTkScrollableFrame(
            main_frame,
            fg_color="transparent",
            scrollbar_button_color=self.colors['accent'],
            scrollbar_button_hover_color=self.colors['accent_hover']
        )
        self.memo_list_frame.grid(row=1, column=0, sticky="nsew")
        self.memo_list_frame.grid_columnconfigure((0, 1, 2), weight=1, uniform="column")
        
    def _clear_memo_cards(self):
        for widget in self.memo_list_frame.winfo_children():
            widget.destroy()
        self._memo_cards.clear()
        gc.collect(0)
        
    def load_memos(self):
        self._clear_memo_cards()
        
        search = self.search_var.get() if hasattr(self, 'search_var') else None
        category = self.selected_category.get() if hasattr(self, 'selected_category') else "全部"
        memos = self.db.get_all_memos(category=category, search=search)
        
        self.category_label.configure(text=f"{category} ({len(memos)})")
        
        if not memos:
            empty_frame = ctk.CTkFrame(self.memo_list_frame, fg_color="transparent")
            empty_frame.grid(row=0, column=0, columnspan=3, pady=100)
            ctk.CTkLabel(
                empty_frame,
                text="暂无备忘录",
                font=FontCache.get(16),
                text_color=self.colors['text_dim']
            ).pack()
            ctk.CTkLabel(
                empty_frame,
                text="点击左侧按钮创建新备忘录",
                font=FontCache.get(12),
                text_color=self.colors['text_dim']
            ).pack(pady=(10, 5))
            return
        
        categories_dict = {c['name']: c['color'] for c in (self._categories_cache or self.db.get_categories())}
        
        for idx, memo in enumerate(memos):
            row = idx // 3
            col = idx % 3
            card = self.create_memo_card(memo, row, col, categories_dict)
            self._memo_cards.append(card)
            
    def create_memo_card(self, memo, row, col, categories_dict):
        cat_color = categories_dict.get(memo['category'], '#6366f1')
        
        card = ctk.CTkFrame(
            self.memo_list_frame,
            fg_color=self.colors['bg_card'],
            corner_radius=12,
            border_width=1,
            border_color=self.colors['border']
        )
        card.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
        
        header = ctk.CTkFrame(card, fg_color="transparent")
        header.pack(fill="x", padx=15, pady=(12, 5))
        
        pin_text = "📌 " if memo['is_pinned'] else ""
        ctk.CTkLabel(
            header,
            text=f"{pin_text}{memo['title']}",
            font=FontCache.get(14, "bold"),
            text_color=self.colors['text'],
            anchor="w"
        ).pack(side="left", fill="x", expand=True)
        
        if memo['priority'] > 0:
            priority_labels = {1: "⭐", 2: "🔥"}
            ctk.CTkLabel(
                header,
                text=priority_labels.get(memo['priority'], ""),
                font=FontCache.get(12)
            ).pack(side="right")
        
        if memo['content']:
            content_preview = memo['content'][:80] + ("..." if len(memo['content']) > 80 else "")
            ctk.CTkLabel(
                card,
                text=content_preview,
                font=FontCache.get(12),
                text_color=self.colors['text_dim'],
                anchor="w",
                justify="left",
                wraplength=250
            ).pack(fill="x", padx=15, pady=(0, 8))
        
        footer = ctk.CTkFrame(card, fg_color="transparent")
        footer.pack(fill="x", padx=15, pady=(0, 12))
        
        cat_badge = ctk.CTkFrame(footer, fg_color=cat_color, corner_radius=4)
        cat_badge.pack(side="left")
        ctk.CTkLabel(
            cat_badge,
            text=memo['category'],
            font=FontCache.get(10),
            text_color="white"
        ).pack(padx=6, pady=2)
        
        try:
            updated = datetime.strptime(memo['updated_at'], '%Y-%m-%d %H:%M:%S')
            time_text = updated.strftime('%m月%d日 %H:%M')
        except:
            time_text = memo['updated_at'][:16] if memo['updated_at'] else ""
        ctk.CTkLabel(
            footer,
            text=time_text,
            font=FontCache.get(10),
            text_color=self.colors['text_dim']
        ).pack(side="right")
        
        btn_frame = ctk.CTkFrame(footer, fg_color="transparent")
        btn_frame.pack(side="right", padx=(0, 10))
        
        memo_id = memo['id']
        is_pinned = memo['is_pinned']
        memo_title = memo['title']
        
        ctk.CTkButton(
            btn_frame,
            text="编辑",
            font=FontCache.get(10),
            width=30,
            height=24,
            fg_color="transparent",
            hover_color=self.colors['accent'],
            command=lambda: self.edit_memo(memo_id)
        ).pack(side="left", padx=2)
        
        ctk.CTkButton(
            btn_frame,
            text="置顶",
            font=FontCache.get(10),
            width=30,
            height=24,
            fg_color="transparent",
            hover_color=self.colors['warning'],
            command=lambda: self.toggle_pin(memo_id, is_pinned)
        ).pack(side="left", padx=2)
        
        ctk.CTkButton(
            btn_frame,
            text="删除",
            font=FontCache.get(10),
            width=30,
            height=24,
            fg_color="transparent",
            hover_color="#ff0000",
            command=lambda: self.delete_memo(memo_id, memo_title)
        ).pack(side="left", padx=2)
        
        return card
        
    def new_memo(self):
        self.open_memo_editor()
        
    def edit_memo(self, memo_id):
        memo = self.db.get_memo_by_id(memo_id)
        if memo:
            self.open_memo_editor(memo)
            
    def open_memo_editor(self, memo=None):
        editor = ctk.CTkToplevel(self)
        editor.title("编辑备忘录" if memo else "新建备忘录")
        editor.geometry("600x500")
        editor.transient(self)
        editor.grab_set()
        
        editor.configure(fg_color=self.colors['bg_dark'])
        
        main_frame = ctk.CTkFrame(editor, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=25, pady=25)
        
        ctk.CTkLabel(
            main_frame,
            text="编辑备忘录" if memo else "新建备忘录",
            font=FontCache.get(20, "bold"),
            text_color=self.colors['accent']
        ).pack(anchor="w", pady=(0, 20))
        
        ctk.CTkLabel(
            main_frame,
            text="标题",
            font=FontCache.get(12, "bold"),
            text_color=self.colors['text_dim']
        ).pack(anchor="w")
        
        title_var = tk.StringVar(value=memo['title'] if memo else "")
        title_entry = ctk.CTkEntry(
            main_frame,
            textvariable=title_var,
            height=38,
            corner_radius=8,
            fg_color=self.colors['input_bg'],
            border_color=self.colors['border']
        )
        title_entry.pack(fill="x", pady=(2, 12))
        
        ctk.CTkLabel(
            main_frame,
            text="内容",
            font=FontCache.get(12, "bold"),
            text_color=self.colors['text_dim']
        ).pack(anchor="w")
        
        content_text = ctk.CTkTextbox(
            main_frame,
            height=200,
            corner_radius=8,
            fg_color=self.colors['input_bg'],
            border_color=self.colors['border'],
            text_color=self.colors['text'],
            font=FontCache.get(13)
        )
        content_text.pack(fill="both", expand=True, pady=(2, 12))
        if memo and memo['content']:
            content_text.insert("1.0", memo['content'])
        
        options_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        options_frame.pack(fill="x", pady=(0, 15))
        
        ctk.CTkLabel(
            options_frame,
            text="分类",
            font=FontCache.get(12),
            text_color=self.colors['text_dim']
        ).pack(side="left")
        
        categories = [c['name'] for c in self.db.get_categories()]
        cat_var = tk.StringVar(value=memo['category'] if memo else "默认")
        cat_menu = ctk.CTkOptionMenu(
            options_frame,
            values=categories,
            variable=cat_var,
            width=120,
            fg_color=self.colors['input_bg'],
            button_color=self.colors['accent']
        )
        cat_menu.pack(side="left", padx=(5, 20))
        
        ctk.CTkLabel(
            options_frame,
            text="优先级",
            font=FontCache.get(12),
            text_color=self.colors['text_dim']
        ).pack(side="left")
        
        priority_var = tk.StringVar(value=str(memo['priority']) if memo else "0")
        priority_menu = ctk.CTkOptionMenu(
            options_frame,
            values=["0 - 普通", "1 - 重要", "2 - 紧急"],
            variable=priority_var,
            width=120,
            fg_color=self.colors['input_bg'],
            button_color=self.colors['accent']
        )
        priority_menu.pack(side="left", padx=5)
        
        btn_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        btn_frame.pack(fill="x")
        
        ctk.CTkButton(
            btn_frame,
            text="取消",
            font=FontCache.get(13),
            fg_color=self.colors['bg_card'],
            hover_color=self.colors['border'],
            height=38,
            corner_radius=8,
            command=editor.destroy
        ).pack(side="right", padx=(10, 0))
        
        def save():
            title = title_var.get().strip()
            if not title:
                messagebox.showwarning("提示", "请输入标题")
                return
            content = content_text.get("1.0", "end-1c")
            category = cat_var.get()
            priority = int(priority_var.get()[0])
            
            if memo:
                self.db.update_memo(memo['id'], title=title, content=content, category=category, priority=priority)
            else:
                self.db.add_memo(title, content, category, priority)
            
            editor.destroy()
            self.load_memos()
            self._update_stats()
            
        ctk.CTkButton(
            btn_frame,
            text="保存",
            font=FontCache.get(13, "bold"),
            fg_color=self.colors['accent'],
            hover_color=self.colors['accent_hover'],
            height=38,
            corner_radius=8,
            command=save
        ).pack(side="right")
        
    def toggle_pin(self, memo_id, is_pinned):
        self.db.update_memo(memo_id, is_pinned=0 if is_pinned else 1)
        self.load_memos()
        
    def delete_memo(self, memo_id, title):
        if messagebox.askyesno("确认删除", f"确定要删除备忘录 '{title}' 吗？"):
            self.db.delete_memo(memo_id)
            self.load_memos()
            self._update_stats()
            
    def change_bg_color(self):
        color = colorchooser.askcolor(
            initialcolor=self.bg_color,
            title="选择背景颜色"
        )
        if color[1]:
            self.bg_color = color[1]
            self.db.set_setting('bg_color', self.bg_color)
            self.colors['bg_dark'] = self.bg_color
            self.configure(fg_color=self.bg_color)
            
    def open_settings(self):
        settings = ctk.CTkToplevel(self)
        settings.title("设置")
        settings.geometry("500x400")
        settings.transient(self)
        settings.grab_set()
        settings.configure(fg_color=self.colors['bg_dark'])
        
        main_frame = ctk.CTkFrame(settings, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=25, pady=25)
        
        ctk.CTkLabel(
            main_frame,
            text="设置",
            font=FontCache.get(20, "bold"),
            text_color=self.colors['accent']
        ).pack(anchor="w", pady=(0, 20))
        
        cat_section = ctk.CTkFrame(main_frame, fg_color=self.colors['bg_card'], corner_radius=10)
        cat_section.pack(fill="x", pady=(0, 15))
        
        ctk.CTkLabel(
            cat_section,
            text="分类管理",
            font=FontCache.get(14, "bold"),
            text_color=self.colors['text']
        ).pack(anchor="w", padx=15, pady=(12, 5))
        
        add_cat_frame = ctk.CTkFrame(cat_section, fg_color="transparent")
        add_cat_frame.pack(fill="x", padx=15, pady=(0, 12))
        
        new_cat_var = tk.StringVar()
        ctk.CTkEntry(
            add_cat_frame,
            textvariable=new_cat_var,
            placeholder_text="新分类名称",
            height=32,
            corner_radius=6,
            fg_color=self.colors['input_bg']
        ).pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        def add_category():
            name = new_cat_var.get().strip()
            if name:
                if self.db.add_category(name):
                    new_cat_var.set("")
                    self._categories_cache = None
                    self.load_categories()
                    messagebox.showinfo("成功", f"分类 '{name}' 已添加")
                else:
                    messagebox.showwarning("提示", "该分类已存在")
                    
        ctk.CTkButton(
            add_cat_frame,
            text="添加",
            width=60,
            height=32,
            fg_color=self.colors['accent'],
            command=add_category
        ).pack(side="right")
        
        cat_list = ctk.CTkFrame(cat_section, fg_color="transparent")
        cat_list.pack(fill="x", padx=15, pady=(0, 12))
        
        for cat in self.db.get_categories():
            cat_row = ctk.CTkFrame(cat_list, fg_color="transparent")
            cat_row.pack(fill="x", pady=2)
            
            ctk.CTkFrame(cat_row, width=12, height=12, fg_color=cat['color'], corner_radius=6).pack(side="left", padx=(0, 8))
            
            ctk.CTkLabel(
                cat_row,
                text=cat['name'],
                font=FontCache.get(12),
                text_color=self.colors['text']
            ).pack(side="left")
            
            if cat['name'] != "默认":
                ctk.CTkButton(
                    cat_row,
                    text="×",
                    width=24,
                    height=24,
                    fg_color="transparent",
                    hover_color="#ff0000",
                    font=FontCache.get(14),
                    command=lambda n=cat['name']: self.delete_category(n, settings)
                ).pack(side="right")
                
        db_section = ctk.CTkFrame(main_frame, fg_color=self.colors['bg_card'], corner_radius=10)
        db_section.pack(fill="x")
        
        ctk.CTkLabel(
            db_section,
            text="数据库",
            font=FontCache.get(14, "bold"),
            text_color=self.colors['text']
        ).pack(anchor="w", padx=15, pady=(12, 5))
        
        ctk.CTkButton(
            db_section,
            text="打开数据库管理器",
            fg_color=self.colors['accent'],
            hover_color=self.colors['accent_hover'],
            command=lambda: [settings.destroy(), self.open_db_manager()]
        ).pack(fill="x", padx=15, pady=(0, 12))
        
    def delete_category(self, name, parent):
        if messagebox.askyesno("确认", f"删除分类 '{name}'？该分类下的备忘录将移至默认分类"):
            self.db.delete_category(name)
            self._categories_cache = None
            parent.destroy()
            self.open_settings()
            self.load_categories()
            self.load_memos()
            
    def open_db_manager(self):
        db_win = ctk.CTkToplevel(self)
        db_win.title("数据库管理器")
        db_win.geometry("900x600")
        db_win.transient(self)
        db_win.grab_set()
        db_win.configure(fg_color=self.colors['bg_dark'])
        
        main_frame = ctk.CTkFrame(db_win, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        main_frame.grid_columnconfigure(0, weight=1)
        main_frame.grid_rowconfigure(1, weight=1)
        
        header = ctk.CTkFrame(main_frame, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        
        ctk.CTkLabel(
            header,
            text="数据库管理器",
            font=FontCache.get(20, "bold"),
            text_color=self.colors['accent']
        ).pack(side="left")
        
        content_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        content_frame.grid(row=1, column=0, sticky="nsew")
        content_frame.grid_columnconfigure(1, weight=1)
        content_frame.grid_rowconfigure(0, weight=1)
        
        tables_frame = ctk.CTkFrame(content_frame, width=180, fg_color=self.colors['bg_card'], corner_radius=10)
        tables_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        tables_frame.grid_propagate(False)
        
        ctk.CTkLabel(
            tables_frame,
            text="数据表",
            font=FontCache.get(13, "bold"),
            text_color=self.colors['text']
        ).pack(padx=15, pady=(12, 8), anchor="w")
        
        tables = self.db.get_all_tables()
        self.selected_table = tk.StringVar(value=tables[0] if tables else "")
        
        for table in tables:
            ctk.CTkButton(
                tables_frame,
                text=table,
                font=FontCache.get(12),
                fg_color="transparent",
                hover_color=self.colors['bg_dark'],
                anchor="w",
                height=30,
                command=lambda t=table: self.show_table_data(t, data_frame)
            ).pack(fill="x", padx=10, pady=1)
            
        right_frame = ctk.CTkFrame(content_frame, fg_color="transparent")
        right_frame.grid(row=0, column=1, sticky="nsew")
        right_frame.grid_rowconfigure(1, weight=1)
        right_frame.grid_columnconfigure(0, weight=1)
        
        sql_frame = ctk.CTkFrame(right_frame, fg_color=self.colors['bg_card'], corner_radius=10)
        sql_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        
        ctk.CTkLabel(
            sql_frame,
            text="SQL 查询",
            font=FontCache.get(12, "bold"),
            text_color=self.colors['text']
        ).pack(anchor="w", padx=12, pady=(8, 4))
        
        sql_input_frame = ctk.CTkFrame(sql_frame, fg_color="transparent")
        sql_input_frame.pack(fill="x", padx=12, pady=(0, 10))
        
        sql_entry = ctk.CTkEntry(
            sql_input_frame,
            placeholder_text="输入 SQL 查询语句...",
            height=34,
            fg_color=self.colors['input_bg'],
            border_color=self.colors['border']
        )
        sql_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        
        def execute_sql():
            sql = sql_entry.get().strip()
            if not sql:
                return
            success, result = self.db.execute_raw_sql(sql)
            if success:
                if isinstance(result, list):
                    self.show_query_result(result, data_frame)
                else:
                    messagebox.showinfo("成功", "SQL 执行成功")
                    if tables:
                        self.show_table_data(self.selected_table.get(), data_frame)
            else:
                messagebox.showerror("错误", f"SQL 执行失败:\n{result}")
                
        ctk.CTkButton(
            sql_input_frame,
            text="执行",
            width=70,
            height=34,
            fg_color=self.colors['accent'],
            command=execute_sql
        ).pack(side="right")
        
        data_frame = ctk.CTkFrame(right_frame, fg_color=self.colors['bg_card'], corner_radius=10)
        data_frame.grid(row=1, column=0, sticky="nsew")
        
        if tables:
            self.show_table_data(tables[0], data_frame)
            
    def show_table_data(self, table_name, container):
        self.selected_table.set(table_name)
        for widget in container.winfo_children():
            widget.destroy()
            
        columns, rows = self.db.get_table_info(table_name)
        
        ctk.CTkLabel(
            container,
            text=f"表: {table_name} ({len(rows)} 行)",
            font=FontCache.get(13, "bold"),
            text_color=self.colors['text']
        ).pack(anchor="w", padx=12, pady=(10, 5))
        
        if not rows:
            ctk.CTkLabel(
                container,
                text="无数据",
                font=FontCache.get(12),
                text_color=self.colors['text_dim']
            ).pack(pady=30)
            return
            
        tree_frame = ctk.CTkFrame(container, fg_color="transparent")
        tree_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        
        col_names = [c['name'] for c in columns]
        tree = ttk.Treeview(tree_frame, columns=col_names, show="headings", style="Custom.Treeview")
        
        for col in col_names:
            tree.heading(col, text=col)
            tree.column(col, width=100, minwidth=60)
            
        for row in rows:
            values = [str(row.get(c, '')) for c in col_names]
            tree.insert('', 'end', values=values)
            
        v_scroll = ctk.CTkScrollbar(tree_frame, orientation="vertical", command=tree.yview)
        h_scroll = ctk.CTkScrollbar(tree_frame, orientation="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)
        
        tree.grid(row=0, column=0, sticky="nsew")
        v_scroll.grid(row=0, column=1, sticky="ns")
        h_scroll.grid(row=1, column=0, sticky="ew")
        
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)
        
    def show_query_result(self, results, container):
        for widget in container.winfo_children():
            widget.destroy()
        
        if not results:
            ctk.CTkLabel(
                container,
                text="查询返回空结果",
                font=FontCache.get(12),
                text_color=self.colors['text_dim']
            ).pack(pady=30)
            return
            
        ctk.CTkLabel(
            container,
            text=f"查询结果 ({len(results)} 行)",
            font=FontCache.get(13, "bold"),
            text_color=self.colors['text']
        ).pack(anchor="w", padx=12, pady=(10, 5))
        
        tree_frame = ctk.CTkFrame(container, fg_color="transparent")
        tree_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        
        col_names = list(results[0].keys())
        tree = ttk.Treeview(tree_frame, columns=col_names, show="headings", style="Custom.Treeview")
        
        for col in col_names:
            tree.heading(col, text=col)
            tree.column(col, width=100, minwidth=60)
            
        for row in results:
            values = [str(row.get(c, '')) for c in col_names]
            tree.insert('', 'end', values=values)
            
        v_scroll = ctk.CTkScrollbar(tree_frame, orientation="vertical", command=tree.yview)
        h_scroll = ctk.CTkScrollbar(tree_frame, orientation="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)
        
        tree.grid(row=0, column=0, sticky="nsew")
        v_scroll.grid(row=0, column=1, sticky="ns")
        h_scroll.grid(row=1, column=0, sticky="ew")
        
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)


def main():
    app = MemoApp()
    app.mainloop()


if __name__ == "__main__":
    main()
