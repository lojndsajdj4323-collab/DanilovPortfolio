"""
YT Competitor Analyzer — Tabbed GUI.
Main tab + per-idea tabs with titles/thumbnails/research inside.
"""

import os, json, threading, shutil, io
import customtkinter as ctk
from datetime import datetime
from PIL import Image as PILImage, ImageTk
from config import SETTINGS_FILE, SUPPORTED_LANGUAGES
from sounds import play_sound
from adspower_utils import list_profiles, connect_to_profile
from project import (
    create_project, list_projects, load_state, save_state,
    detect_stage, stage_label, rebuild_state_from_files, delete_project,
    archive_and_reset
)

ctk.set_appearance_mode("dark")
# Единая тёмно-фиолетовая тема (фиолетовый #8b5cf6 — как в StockRyad).
# Файл рядом с gui.py; задаёт цвета всех стандартных виджетов (вкладки, поля,
# чекбоксы, ползунки), чтобы ничего не оставалось синим по умолчанию.
ctk.set_default_color_theme(os.path.join(os.path.dirname(os.path.abspath(__file__)), "purple_theme.json"))

# ── ПАЛИТРА (тёмно-фиолетовая). Меняй значения здесь — перекрасится всё. ──
A ="#7a67e8"  # акцент: нейтральные кнопки (фиолетовый)
AH="#a78bfa"  # акцент hover
BD="#15101f"  # фон базовый (окно/панели)
BC="#241a3a"  # фон карточек/фреймов
BI="#2e2148"  # фон вставок/полей (инсет)
T ="#ede7fb"  # текст основной
TD="#8b7ea8"  # текст приглушённый (лавандово-серый)
S ="#34d399"  # позитив/успех (изумрудно-зелёный)
E ="#fb7185"  # опасное/предупреждение (роза)
G ="#8b5cf6"  # главный CTA (яркий фиолетовый) — создать/подтвердить/запуск
ST="#40315f"  # обводка «стекла» (тонкая рамка карточек)
# ── различающие акценты (чтобы не путать функции) ──
CMP ="#6b7aa8"  # «Конкурент» (сине-серый) — отличать от «Мой канал» (G)
TEAL="#2bb8c4"  # «Отнести на монтаж» / доп. акцент (бирюза)
AMB ="#e0a542"  # «Скопировать промпт» / тёплый акцент (янтарь)


class ScreenshotSlot(ctk.CTkFrame):
    """A single screenshot slot: supports Ctrl+V paste and file browse."""

    # Class-level ref to the currently focused slot
    _active_slot = None

    def __init__(self, master, label_text="latest", save_dir="", file_prefix="my",
                 slot_type="latest", **kw):
        super().__init__(master, fg_color=BI, corner_radius=6, width=170, height=120, **kw)
        self.save_dir = save_dir
        self.file_prefix = file_prefix
        self.slot_type = slot_type
        self.image_path = ""
        self._preview_ref = None
        self._pil_image = None  # Keep PIL image in memory until saved

        self.pack_propagate(False)
        self.configure(cursor="hand2")

        self.label = ctk.CTkLabel(self, text=label_text.upper(),
            font=ctk.CTkFont(size=9, weight="bold"), text_color=TD)
        self.label.pack(anchor="w", padx=4, pady=(3, 0))

        self.preview_lbl = ctk.CTkLabel(self, text="Кликни, потом\nCtrl+V",
            font=ctk.CTkFont(size=10), text_color="#6b6193")
        self.preview_lbl.pack(expand=True, fill="both", padx=4, pady=2)

        btn_row = ctk.CTkFrame(self, fg_color="transparent", height=22)
        btn_row.pack(fill="x", padx=3, pady=(0, 3))
        ctk.CTkButton(btn_row, text="Browse", width=55, height=20,
            fg_color=A, hover_color=AH, font=ctk.CTkFont(size=9),
            command=self._browse).pack(side="left", padx=(0, 2))
        self.clear_btn = ctk.CTkButton(btn_row, text="x", width=22, height=20,
            fg_color=E, hover_color="#e11d48", font=ctk.CTkFont(size=9),
            command=self._clear)
        self.clear_btn.pack(side="right")
        self.clear_btn.pack_forget()

        # Click anywhere on this slot -> activate it
        for w in (self, self.label, self.preview_lbl):
            w.bind("<Button-1>", self._focus_slot)

        # Ctrl+V on the whole top-level window — only the active slot reacts
        self.after(100, self._bind_global_paste)

    def _bind_global_paste(self):
        """Bind Ctrl+V at the top-level window so it works regardless of Tk focus."""
        top = self.winfo_toplevel()
        # Only bind once per window
        if not getattr(top, "_paste_bound", False):
            top.bind_all("<Control-v>", ScreenshotSlot._global_paste)
            top._paste_bound = True

    @staticmethod
    def _global_paste(event):
        """Route Ctrl+V to whichever slot is currently active."""
        slot = ScreenshotSlot._active_slot
        if slot:
            slot._on_paste()

    def _focus_slot(self, event=None):
        # Deactivate previous
        prev = ScreenshotSlot._active_slot
        if prev and prev.winfo_exists():
            prev.configure(border_width=0)
            try: prev.preview_lbl.configure(text_color="#6b6193")
            except Exception: pass

        # Activate this one
        ScreenshotSlot._active_slot = self
        self.configure(border_width=2, border_color=S)
        if not self._pil_image:
            self.preview_lbl.configure(text_color=S, text="Жми Ctrl+V")

    def _on_paste(self, event=None):
        try:
            from PIL import ImageGrab
            img = ImageGrab.grabclipboard()
            if img and hasattr(img, 'save'):
                self._set_image(img)
        except Exception:
            pass

    def _browse(self):
        from tkinter import filedialog
        fp = filedialog.askopenfilename(
            filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.webp")])
        if fp:
            img = PILImage.open(fp)
            self._set_image(img)

    def _set_image(self, img):
        self._pil_image = img.copy()

        # Save to file if save_dir is set
        if self.save_dir and os.path.isdir(self.save_dir):
            fname = f"{self.file_prefix}_{self.slot_type}.png"
            self.image_path = os.path.join(self.save_dir, fname)
            img.save(self.image_path, "PNG")

        # Show preview
        preview = img.copy()
        preview.thumbnail((160, 90))
        ctk_img = ctk.CTkImage(light_image=preview, dark_image=preview, size=preview.size)
        self.preview_lbl.configure(image=ctk_img, text="")
        self._preview_ref = ctk_img
        self.clear_btn.pack(side="right")

    def _clear(self):
        self.image_path = ""
        self._pil_image = None
        self.preview_lbl.configure(image=None, text="Кликни, потом\nCtrl+V", text_color="#6b6193")
        self._preview_ref = None
        self.configure(border_width=0)
        self.clear_btn.pack_forget()
        if ScreenshotSlot._active_slot is self:
            ScreenshotSlot._active_slot = None
        # Delete file if exists
        if self.save_dir:
            fname = f"{self.file_prefix}_{self.slot_type}.png"
            fp = os.path.join(self.save_dir, fname)
            if os.path.exists(fp):
                try: os.remove(fp)
                except Exception: pass

    def has_image(self):
        return self._pil_image is not None or bool(self.image_path and os.path.exists(self.image_path))

    def save_to_dir(self, save_dir, file_prefix):
        """Save the in-memory image to a specific directory."""
        self.save_dir = save_dir
        self.file_prefix = file_prefix
        if self._pil_image:
            fname = f"{file_prefix}_{self.slot_type}.png"
            self.image_path = os.path.join(save_dir, fname)
            self._pil_image.save(self.image_path, "PNG")

    def update_save_dir(self, save_dir, file_prefix):
        self.save_dir = save_dir
        self.file_prefix = file_prefix


class ChannelCard(ctk.CTkFrame):
    """A channel card with name + 1-5 screenshot slots."""

    MAX_SLOTS = 5

    def __init__(self, master, card_type="my", index=0, on_remove=None,
                 slot_names=None, **kw):
        super().__init__(master, fg_color=BC, corner_radius=8, border_width=2,
            border_color=G if card_type == "my" else CMP, **kw)
        self.card_type = card_type
        self.index = index
        self.slots = []

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=8, pady=(6, 3))

        type_text = "МОЙ КАНАЛ" if card_type == "my" else f"КОНКУРЕНТ {index}"
        type_color = G if card_type == "my" else CMP
        ctk.CTkLabel(header, text=type_text, font=ctk.CTkFont(size=11, weight="bold"),
            text_color=type_color).pack(side="left", padx=(0, 6))

        self.name_entry = ctk.CTkEntry(header, height=26,
            placeholder_text="Имя канала...",
            fg_color=BI, border_color="#40315f", font=ctk.CTkFont(size=11))
        self.name_entry.pack(side="left", fill="x", expand=True, padx=(0, 4))

        ctk.CTkButton(header, text="+скрин", width=55, height=24,
            fg_color=A, hover_color=AH, font=ctk.CTkFont(size=9),
            command=self._add_slot).pack(side="right", padx=(0, 4))

        self._remove_btn = ctk.CTkButton(header, text="x", width=24, height=24,
            fg_color=E, hover_color="#e11d48", font=ctk.CTkFont(size=10),
            command=on_remove if on_remove else lambda: None)
        self._remove_btn.pack(side="right")

        self.slots_row = ctk.CTkFrame(self, fg_color="transparent")
        self.slots_row.pack(fill="x", padx=8, pady=(0, 6))

        # Create initial slots
        if slot_names is None:
            slot_names = ["latest", "popular"]
        for sn in slot_names:
            self._add_slot(sn)

    def _add_slot(self, name=None):
        if len(self.slots) >= self.MAX_SLOTS:
            return
        if name is None:
            name = f"screen{len(self.slots)+1}"
        prefix = "my" if self.card_type == "my" else f"comp{self.index}"
        slot = ScreenshotSlot(self.slots_row, label_text=name,
            file_prefix=prefix, slot_type=name)
        slot.pack(side="left", padx=(0, 4))
        self.slots.append(slot)

    def get_name(self):
        return self.name_entry.get().strip()

    def has_screenshots(self):
        return any(s.has_image() for s in self.slots)

    def get_slot_names(self):
        return [s.slot_type for s in self.slots]

    def screenshot_count(self):
        return sum(1 for s in self.slots if s.has_image())


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("YT Competitor Analyzer")
        self.geometry("1080x920")
        self.configure(fg_color=BD)
        try:
            self.attributes("-alpha", 0.965)  # лёгкая прозрачность — эффект «стекла»
        except Exception:
            pass

        self.driver=self.tab_handles=self.project_dir=None
        self.ideas=[]; self.selected_ideas=[]; self.my_popular_path=None
        self._stop_requested=False
        self.project_language="English"

        self._load_settings()
        self._build()
        self._populate_settings()
        self._refresh_profiles()
        self._refresh_projects()

    # ── Settings ──
    def _load_settings(self):
        self.settings={"profile_id":""}
        if os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE,"r",encoding="utf-8") as f: self.settings.update(json.load(f))
            except Exception: pass

    def _save_settings(self):
        try:
            with open(SETTINGS_FILE,"w",encoding="utf-8") as f: json.dump(self.settings,f,ensure_ascii=False,indent=2)
        except Exception: pass

    def _populate_settings(self):
        pass  # No URL fields to populate anymore

    def _on_language_changed(self, choice):
        self.project_language=choice
        if self.project_dir:
            save_state(self.project_dir,{"language":choice})
            self.log(f"Язык контента: {choice}","info")

    # ── Build ──
    def _build(self):
        self.tv=ctk.CTkTabview(self,fg_color=BD,segmented_button_fg_color=BC,
            segmented_button_selected_color=A,segmented_button_unselected_color=BI)
        self.tv.pack(fill="both",expand=True,padx=8,pady=8)
        self.t_main=self.tv.add("Главная")
        self._build_main()

    def _build_main(self):
        t=self.t_main
        # Profile
        pf=ctk.CTkFrame(t,fg_color=BC,corner_radius=8);pf.pack(fill="x",padx=8,pady=(4,3))
        pr=ctk.CTkFrame(pf,fg_color="transparent");pr.pack(fill="x",padx=8,pady=6)
        ctk.CTkLabel(pr,text="Профиль:",font=ctk.CTkFont(size=11),text_color=TD).pack(side="left",padx=(0,4))
        self.pvar=ctk.StringVar(value="...")
        self.pmenu=ctk.CTkOptionMenu(pr,variable=self.pvar,values=["..."],width=300,height=30,
            fg_color=BI,button_color=A,button_hover_color=AH,font=ctk.CTkFont(size=11))
        self.pmenu.pack(side="left",fill="x",expand=True,padx=(0,4))
        ctk.CTkButton(pr,text="↻",width=30,height=30,fg_color=A,hover_color=AH,command=self._refresh_profiles).pack(side="left")

        mid=ctk.CTkFrame(t,fg_color="transparent");mid.pack(fill="both",expand=True,padx=8,pady=3)
        mid.columnconfigure(0,weight=1);mid.columnconfigure(1,weight=2)
        mid.rowconfigure(0,weight=1)

        # Projects (left column)
        pjf=ctk.CTkFrame(mid,fg_color=BC,corner_radius=8);pjf.grid(row=0,column=0,sticky="nsew",padx=(0,2))
        ctk.CTkLabel(pjf,text="Проекты",font=ctk.CTkFont(size=12,weight="bold"),text_color=G).pack(anchor="w",padx=8,pady=(6,2))
        self.pj_scroll=ctk.CTkScrollableFrame(pjf,fg_color="transparent",height=110)
        self.pj_scroll.pack(fill="both",expand=True,padx=4,pady=(0,4))

        # Screenshot cards (right column)
        sf=ctk.CTkFrame(mid,fg_color=BC,corner_radius=8);sf.grid(row=0,column=1,sticky="nsew",padx=(2,0))
        sh=ctk.CTkFrame(sf,fg_color="transparent");sh.pack(fill="x",padx=8,pady=(6,2))
        ctk.CTkLabel(sh,text="Скриншоты каналов",font=ctk.CTkFont(size=12,weight="bold"),text_color=G).pack(side="left")
        ctk.CTkButton(sh,text="+Конкурент",width=80,height=24,fg_color=CMP,hover_color="#8493c2",
            font=ctk.CTkFont(size=10),command=self._add_competitor_card).pack(side="right",padx=(4,0))
        ctk.CTkButton(sh,text="+Мой канал",width=80,height=24,fg_color=G,hover_color="#7c3aed",
            text_color="#15101f",font=ctk.CTkFont(size=10),command=self._add_my_card).pack(side="right")

        self.cards_scroll=ctk.CTkScrollableFrame(sf,fg_color="transparent")
        self.cards_scroll.pack(fill="both",expand=True,padx=4,pady=(0,4))
        self.channel_cards=[]

        # Bottom buttons row 1: СОЗДАТЬ ПРОЕКТ + СОХРАНИТЬ
        bf1=ctk.CTkFrame(t,fg_color="transparent");bf1.pack(fill="x",padx=8,pady=(3,1))
        ctk.CTkButton(bf1,text="СОЗДАТЬ ПРОЕКТ",height=32,fg_color=G,hover_color="#7c3aed",
            text_color="#15101f",font=ctk.CTkFont(size=12,weight="bold"),
            command=self._on_create_project).pack(side="left",fill="x",expand=True,padx=(0,4))
        ctk.CTkButton(bf1,text="СОХРАНИТЬ",width=110,height=32,fg_color=S,hover_color="#12b886",
            text_color="#15101f",font=ctk.CTkFont(size=11,weight="bold"),
            command=self._on_save_screenshots).pack(side="left",padx=(0,4))
        ctk.CTkButton(bf1,text="СТОП",width=70,height=32,fg_color=E,hover_color="#e11d48",
            text_color=T,font=ctk.CTkFont(size=11,weight="bold"),command=self._on_stop).pack(side="right")
        ctk.CTkButton(bf1,text="НОВЫЙ ЦИКЛ",width=120,height=32,fg_color="#e8823a",hover_color="#c85a1e",
            text_color=T,font=ctk.CTkFont(size=11,weight="bold"),command=self._on_new_cycle).pack(side="right",padx=(0,4))

        # Language selector
        lf_lang=ctk.CTkFrame(t,fg_color="transparent");lf_lang.pack(fill="x",padx=8,pady=(1,1))
        ctk.CTkLabel(lf_lang,text="Язык контента:",font=ctk.CTkFont(size=11),text_color=TD).pack(side="left",padx=(0,4))
        self.lang_var=ctk.StringVar(value="English")
        self.lang_menu=ctk.CTkOptionMenu(lf_lang,variable=self.lang_var,
            values=list(SUPPORTED_LANGUAGES.keys()),width=160,height=28,
            fg_color=BI,button_color=A,button_hover_color=AH,font=ctk.CTkFont(size=11),
            command=self._on_language_changed)
        self.lang_menu.pack(side="left")
        ctk.CTkLabel(lf_lang,text="(названия, превью, сценарий — на выбранном; анализ — на русском)",
            font=ctk.CTkFont(size=9),text_color=TD).pack(side="left",padx=(8,0))

        # Notes for analysis
        nf=ctk.CTkFrame(t,fg_color="transparent");nf.pack(fill="x",padx=8,pady=(1,0))
        ctk.CTkLabel(nf,text="Заметки к анализу (необязательно):",font=ctk.CTkFont(size=11),text_color=TD).pack(anchor="w")
        self.analysis_notes=ctk.CTkTextbox(nf,fg_color=BI,text_color=T,
            font=ctk.CTkFont(size=11),corner_radius=6,height=60)
        self.analysis_notes.pack(fill="x",pady=(2,0))

        # Bottom buttons row 2: АНАЛИЗ
        bf2=ctk.CTkFrame(t,fg_color="transparent");bf2.pack(fill="x",padx=8,pady=(1,2))
        ctk.CTkButton(bf2,text="▶  АНАЛИЗ",height=40,fg_color=A,hover_color=AH,
            font=ctk.CTkFont(size=14,weight="bold"),command=self._on_run_analysis).pack(fill="x")

        # Delivery: разложить готовые папки проекта по языковым папкам (для монтажа)
        bf_del=ctk.CTkFrame(t,fg_color="transparent");bf_del.pack(fill="x",padx=8,pady=(1,2))
        ctk.CTkButton(bf_del,text="📦 Отнести на монтаж",height=32,fg_color=TEAL,hover_color="#3ccdd9",
            text_color="#08313a",font=ctk.CTkFont(size=12,weight="bold"),
            command=self._on_deliver_to_editing).pack(fill="x")

        # Log
        lf=ctk.CTkFrame(t,fg_color=BC,corner_radius=8);lf.pack(fill="both",expand=True,padx=8,pady=(2,4))
        lh=ctk.CTkFrame(lf,fg_color="transparent");lh.pack(fill="x",padx=8,pady=(6,2))
        ctk.CTkLabel(lh,text="Лог",font=ctk.CTkFont(size=12,weight="bold"),text_color=TD).pack(side="left")
        self.log_box=ctk.CTkTextbox(lf,fg_color="#100c1a",text_color="#cbc5e4",
            font=ctk.CTkFont(family="Consolas",size=11),corner_radius=6,state="disabled")
        self.log_box.pack(fill="both",expand=True,padx=6,pady=(0,6))

    # ── Helpers ──
    def _safe_delete_tab(self,name):
        try:
            if self.tv.get()==name: self.tv.set("Главная"); self.update_idletasks()
            self.tv.delete(name)
        except Exception: pass

    def _on_stop(self):
        self._stop_requested=True
        self.log("СТОП запрошен...","err")
        if self.project_dir: save_state(self.project_dir,{"stop_requested":True})

    def _check_stop(self):
        if self._stop_requested:
            self.log("Остановлено","err"); self._stop_requested=False; return True
        return False

    def _on_deliver_to_editing(self):
        """Разложить готовые папки видео текущего проекта в его языковую папку на Рабочем столе (для монтажа)."""
        from config import DELIVERY_TARGETS
        if not self.project_dir:
            self.log("Сначала открой проект!", "err"); return
        proj_base = os.path.basename(self.project_dir).lower()
        entry = next((e for e in DELIVERY_TARGETS if e["match"] in proj_base), None)
        if not entry:
            self.log(f"Проект «{os.path.basename(self.project_dir)}» не в таблице раскладки — "
                     f"не знаю, в какую языковую папку класть (добавь его в DELIVERY_TARGETS, config.py).", "err")
            return
        threading.Thread(target=self._run_deliver_to_editing, args=(entry,), daemon=True).start()

    def _run_deliver_to_editing(self, entry):
        import shutil, datetime
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        dest_root = os.path.join(desktop, entry["folder"])
        if not os.path.isdir(dest_root):
            try:
                os.makedirs(dest_root, exist_ok=True)
                self.log(f"Создал языковую папку: {dest_root}", "info")
            except OSError as e:
                self.log(f"Не удалось создать папку {dest_root}: {e}", "err"); return
        date = datetime.datetime.now().strftime("%d-%m")
        target_name = f"{entry['prefix']} {date} {entry['name']}"
        target_dir = os.path.join(dest_root, target_name)
        try:
            os.makedirs(target_dir, exist_ok=True)
        except OSError as e:
            self.log(f"Не удалось создать {target_dir}: {e}", "err"); return

        self.log(f"📦 Раскладываю в: {entry['folder']}\\{target_name}", "step")
        copied = 0
        all_ok = True
        for idea in self.selected_ideas:
            title = idea.get("title", "")
            safe = "".join(c for c in title if c.isalnum() or c in " _-")[:80].strip()
            if not safe:
                continue
            src = os.path.join(self.project_dir, safe)
            if not os.path.isdir(src):
                self.log(f"  ⚠️ нет готовой папки для «{title[:40]}» — пропускаю", "err")
                all_ok = False
                continue
            dst = os.path.join(target_dir, safe)
            try:
                if os.path.isdir(dst):
                    shutil.rmtree(dst)
                shutil.copytree(src, dst)
                copied += 1
            except OSError as e:
                self.log(f"  ⚠️ ошибка копирования «{safe[:40]}»: {e}", "err")
                all_ok = False
                continue
            # Проверка содержимого папки — сразу видно, всё ли на месте
            total, _n, issues = self._check_delivery_folder(dst)
            if issues:
                all_ok = False
                self.log(f"  ⚠️ {safe[:45]} — {total} файлов | {', '.join(issues)}", "err")
            else:
                self.log(f"  ✅ {safe[:45]} — {total} файлов (3 превью + сценарий + ресёрч + описание + SEO)", "ok")

        if copied:
            if all_ok:
                self.log(f"📦 ГОТОВО: {target_name} — {copied} папок, всё на месте ✅", "done")
            else:
                self.log(f"📦 {target_name} — скопировано {copied} папок, НО есть замечания ⚠️ (смотри выше)", "err")
            play_sound("pipeline_done")
        else:
            self.log("📦 Не нашёл готовых папок видео в проекте — нечего отправлять", "err")

    @staticmethod
    def _check_delivery_folder(folder):
        """Проверка содержимого папки-доставки: ждём 3 превью + ресёрч + сценарий + описание + SEO.
        Возвращает (всего_файлов, кол-во_превью, список_замечаний)."""
        try:
            files = [f for f in os.listdir(folder) if os.path.isfile(os.path.join(folder, f))]
        except OSError:
            return 0, 0, ["папка не читается"]
        low = [f.lower() for f in files]
        n_prev = len([f for f in low if f.startswith("preview")])
        has_research = "research.md" in low
        has_desc = "description.txt" in low
        has_seo = "seo.txt" in low
        has_script = len([f for f in low if f.endswith(".txt") and f not in ("description.txt", "seo.txt")]) >= 1
        issues = []
        if n_prev != 3: issues.append(f"превью {n_prev} (надо 3)")
        if not has_research: issues.append("нет ресёрча")
        if not has_script: issues.append("нет сценария")
        if not has_desc: issues.append("нет описания")
        if not has_seo: issues.append("нет SEO")
        # Файл может быть на месте, но с мусором внутри: служебная строка Claude или
        # оставшийся маркер ===DESC_START===. Раньше такая папка получала зелёную
        # галочку «всё на месте», и мусор уезжал на монтаж (2026-07-20, Бюро руин).
        if has_desc:
            issues += App._check_description_content(os.path.join(folder, "description.txt"))
        return len(files), n_prev, issues

    @staticmethod
    def _check_description_content(path):
        """Замечания по содержимому description.txt (пустой список = всё чисто)."""
        from scriptwriter import clean_description_text
        try:
            with open(path, "r", encoding="utf-8") as f:
                text = f.read()
        except OSError:
            return ["описание не читается"]
        problems = []
        if "DESC_START" in text or "DESC_END" in text:
            problems.append("в описании остался служебный маркер")
        elif clean_description_text(text).strip() != text.strip():
            problems.append("в описании служебная строка Claude")
        if len(text.strip()) < 200:
            problems.append(f"описание подозрительно короткое ({len(text.strip())} зн.)")
        return problems

    def _on_new_cycle(self):
        """Archive current ideas and reset project for a new analysis cycle."""
        if not self.project_dir:
            self.log("Сначала открой проект!", "err")
            return
        if not self.selected_ideas:
            self.log("Нет выбранных идей для архивации", "err")
            return

        count = archive_and_reset(self.project_dir)

        # Close all idea tabs
        for i in range(len(self.selected_ideas)):
            self._safe_delete_tab(f"Идея {i+1}")
        self._safe_delete_tab("Выбор идей")

        # Reset in-memory state
        self.ideas = []
        self.selected_ideas = []

        # Clear screenshot slots in UI (files already moved to archive by archive_and_reset)
        for card in self.channel_cards:
            for slot in card.slots:
                slot._clear()

        self._refresh_projects()
        self.tv.set("Главная")
        self.log(f"Новый цикл! {count} идей архивировано. Вставь свежие скриншоты и нажми АНАЛИЗ.", "done")

    def log(self,text,tag=None):
        def _do():
            self.log_box.configure(state="normal")
            ts=datetime.now().strftime("%H:%M:%S")
            pfx={"ok":"  ✓ ","err":"  ✗ ","wait":"  ⏳ ","info":"  ℹ ","step":"\n━━ ","done":"\n  ★ "}.get(tag,"  ")
            self.log_box.insert("end",f"[{ts}]{pfx}{text}\n")
            self.log_box.see("end");self.log_box.configure(state="disabled")
        self.after(0,_do)
        # Auto-play sounds based on tag
        if tag=="done": play_sound("success")
        elif tag=="err": play_sound("error")

    def _refresh_profiles(self):
        self.profiles_map={}
        try:
            for p in list_profiles():
                pid=p.get("user_id",p.get("id",""));nm=p.get("name",p.get("remark",pid))
                d=f"{nm}  [{pid[:8]}]";self.profiles_map[d]=pid
            self.pmenu.configure(values=list(self.profiles_map.keys()))
            sv=self.settings.get("profile_id","")
            m=next((d for d,pid in self.profiles_map.items() if pid==sv),None)
            self.pvar.set(m or (list(self.profiles_map.keys())[0] if self.profiles_map else "Нет"))
        except Exception: self.pmenu.configure(values=["Открой профиль в AdsPower"]);self.pvar.set("Открой профиль в AdsPower")

    def _refresh_projects(self):
        for w in self.pj_scroll.winfo_children(): w.destroy()
        for handle,path,stage,created in list_projects():
            r=ctk.CTkFrame(self.pj_scroll,fg_color="transparent");r.pack(fill="x",pady=1)
            ctk.CTkLabel(r,text=created,font=ctk.CTkFont(size=9),text_color=TD).pack(side="left",padx=(0,4))
            ctk.CTkLabel(r,text=handle,font=ctk.CTkFont(size=11,weight="bold"),text_color=T).pack(side="left")
            ctk.CTkLabel(r,text=f" {stage_label(stage)}",font=ctk.CTkFont(size=9),text_color=G).pack(side="left",padx=2)
            ctk.CTkButton(r,text="x",width=22,height=22,fg_color=E,hover_color="#e11d48",
                font=ctk.CTkFont(size=10),command=lambda p=path:self._delete_project(p)).pack(side="right",padx=(2,0))
            ctk.CTkButton(r,text="Открыть",width=55,height=22,fg_color=A,hover_color=AH,
                font=ctk.CTkFont(size=9),command=lambda p=path:self._open_project(p)).pack(side="right")

    def _delete_project(self,path):
        delete_project(path);self._refresh_projects();self.log(f"Удалён: {os.path.basename(path)}","info")

    def _add_my_card(self):
        # Only allow one "my" card
        if any(c.card_type == "my" for c in self.channel_cards):
            self.log("Уже есть карточка 'Мой канал'", "err")
            return
        card = ChannelCard(self.cards_scroll, card_type="my", index=0, on_remove=None)
        card.pack(fill="x", pady=2)
        card._remove_btn.configure(command=lambda cc=card: self._remove_card(cc))
        self.channel_cards.append(card)

    def _add_competitor_card(self):
        comp_count = sum(1 for c in self.channel_cards if c.card_type == "competitor") + 1
        card = ChannelCard(self.cards_scroll, card_type="competitor", index=comp_count, on_remove=None)
        card.pack(fill="x", pady=2)
        card._remove_btn.configure(command=lambda cc=card: self._remove_card(cc))
        self.channel_cards.append(card)

    def _remove_card(self, card):
        if card in self.channel_cards:
            self.channel_cards.remove(card)
        card.destroy()
        # Re-index competitor cards
        comp_idx = 1
        for c in self.channel_cards:
            if c.card_type == "competitor":
                c.index = comp_idx
                comp_idx += 1

    def _restore_channel_cards(self, state, project_dir):
        """Restore channel cards from project state + load existing screenshots."""
        # Clear existing cards
        for card in self.channel_cards:
            card.destroy()
        self.channel_cards = []

        channels = state.get("channels", [])
        ss_dir = os.path.join(project_dir, "screenshots")

        if not channels:
            # Legacy project — try to reconstruct from screenshots on disk
            if os.path.exists(ss_dir):
                files = [f for f in os.listdir(ss_dir) if f.endswith(".png")]
                # Collect slots per prefix
                prefix_slots = {}  # prefix -> set of slot_types
                for f in files:
                    base = f.replace(".png", "")
                    parts = base.split("_", 1)
                    if len(parts) == 2:
                        prefix_slots.setdefault(parts[0], set()).add(parts[1])
                if "my" in prefix_slots:
                    channels.append({"type": "my", "name": state.get("project_name", ""),
                                     "index": 0, "slots": sorted(prefix_slots["my"])})
                for pref in sorted(prefix_slots):
                    if pref.startswith("comp") and pref[4:].isdigit():
                        ci = int(pref[4:])
                        channels.append({"type": "competitor", "name": "",
                                         "index": ci, "slots": sorted(prefix_slots[pref])})

        for ch in channels:
            ctype = ch.get("type", "competitor")
            idx = ch.get("index", 0)
            name = ch.get("name", "")
            slot_names = ch.get("slots", ["latest", "popular"])

            card = ChannelCard(self.cards_scroll, card_type=ctype, index=idx,
                on_remove=None, slot_names=slot_names)
            card.pack(fill="x", pady=2)
            card._remove_btn.configure(command=lambda cc=card: self._remove_card(cc))
            if name:
                card.name_entry.insert(0, name)

            # Load existing screenshots as previews
            prefix = "my" if ctype == "my" else f"comp{idx}"
            for slot in card.slots:
                slot.save_dir = ss_dir
                slot.file_prefix = prefix
                fname = f"{prefix}_{slot.slot_type}.png"
                fpath = os.path.join(ss_dir, fname)
                if os.path.exists(fpath):
                    try:
                        img = PILImage.open(fpath)
                        slot.image_path = fpath
                        slot._pil_image = img.copy()
                        preview = img.copy()
                        preview.thumbnail((160, 90))
                        ctk_img = ctk.CTkImage(light_image=preview, dark_image=preview, size=preview.size)
                        slot.preview_lbl.configure(image=ctk_img, text="")
                        slot._preview_ref = ctk_img
                        slot.clear_btn.pack(side="right")
                    except Exception:
                        pass

            self.channel_cards.append(card)

    def _ensure_driver(self):
        if self.driver: return True
        pid=self.profiles_map.get(self.pvar.get())
        if not pid: self.log("Выбери профиль!","err");return False
        self.settings["profile_id"]=pid;self._save_settings()
        try:
            self.log("Подключение...","wait")
            self.driver=connect_to_profile(pid)
            from core import find_existing_tabs
            self.tab_handles=find_existing_tabs(self.driver,log=self.log)
            self.log("Подключено","ok");return True
        except Exception as e: self.log(f"Ошибка: {e}","err");return False

    # ══════════════════════════════════════════════════════════
    # PROJECT OPEN / NEW
    # ══════════════════════════════════════════════════════════
    def _open_project(self,pd):
        self.project_dir=pd
        state=rebuild_state_from_files(pd)
        if not state: self.log("Ошибка загрузки","err");return
        self.ideas=state.get("ideas",[])
        self.selected_ideas=state.get("selected_ideas",[])
        self.my_popular_path=state.get("my_popular_path","")
        self.project_language=state.get("language","English")
        self.lang_var.set(self.project_language)
        stage=state.get("stage","created")

        self.log(f"Проект: {os.path.basename(pd)}","step")
        self.log(f"Этап: {stage_label(stage)}, идей: {len(self.ideas)}","info")

        # Restore channel cards from saved state
        self._restore_channel_cards(state, pd)

        # Open idea tabs — restore saved data per idea
        ideas_data = state.get("ideas_data", {})
        if self.selected_ideas:
            for i,idea in enumerate(self.selected_ideas):
                # Restore saved per-idea data
                saved = ideas_data.get(str(i), {})
                if saved.get("title"): idea["title"] = saved["title"]
                if saved.get("title_ru"): idea["title_ru"] = saved["title_ru"]
                if saved.get("title_alt1"): idea["title_alt1"] = saved["title_alt1"]
                if saved.get("title_alt2"): idea["title_alt2"] = saved["title_alt2"]
                if saved.get("thumb_text"): idea["thumb_text"] = saved["thumb_text"]
                if saved.get("thumb_text_reasoning"): idea["thumb_text_reasoning"] = saved["thumb_text_reasoning"]
                if saved.get("confidence"): idea["confidence"] = saved["confidence"]
                if saved.get("analysis"): idea["analysis"] = saved["analysis"]
                if saved.get("description"): idea["description"] = saved["description"]
                if saved.get("objects"): idea["objects"] = saved["objects"]
                if saved.get("scene"): idea["scene"] = saved["scene"]
                idea["_title_variants"] = saved.get("title_variants", [])
                idea["_chosen_titles"] = saved.get("chosen_titles", [])
                idea["_generated_thumbs"] = saved.get("generated_thumbs", [])
                idea["_chosen_thumbs"] = saved.get("chosen_thumbs", [])
                idea["_step_done_titles"] = saved.get("step_titles", False)
                idea["_step_done_thumbs"] = saved.get("step_thumbs", False)
                idea["_research_text"] = saved.get("research_text", "")
                idea["_video_dir"] = saved.get("video_dir", "")
                idea["_research_path"] = saved.get("research_path", "")
                idea["_step_done_research"] = saved.get("step_research", False)
                idea["_step_done_script"] = saved.get("step_script", False)
                # Load research from file if not in state
                if not idea["_research_text"] and idea["_research_path"]:
                    rp = idea["_research_path"]
                    if os.path.exists(rp):
                        with open(rp, "r", encoding="utf-8") as f:
                            idea["_research_text"] = f.read()

                self._create_idea_tab_lazy(i, idea)

            self.tv.set("Идея 1")
            self._on_tab_changed()
        elif self.ideas:
            self._open_ideas_picker()
        else:
            # Project opened but no ideas yet — user can add/edit screenshots and run analysis
            self.log("Проект загружен. Добавь скриншоты и нажми АНАЛИЗ.", "info")

    def _collect_channels_data(self):
        """Collect channel info from cards for saving to project state."""
        channels = []
        for card in self.channel_cards:
            channels.append({
                "type": card.card_type,
                "name": card.get_name(),
                "index": card.index,
                "slots": card.get_slot_names(),
            })
        return channels

    def _on_create_project(self):
        """Create project immediately — no screenshots required yet."""
        if self.project_dir:
            self.log("Проект уже создан. Используй СОХРАНИТЬ или АНАЛИЗ.", "err")
            return
        if not self.channel_cards:
            self.log("Добавь хотя бы 1 канал!", "err"); return

        my_cards = [c for c in self.channel_cards if c.card_type == "my"]
        first_name = (my_cards[0].get_name() if my_cards else
                      self.channel_cards[0].get_name()) or "Project"
        channels = self._collect_channels_data()

        self.project_language = self.lang_var.get()
        self.project_dir = create_project(project_name=first_name, channels=channels)
        save_state(self.project_dir, {"language": self.project_language})
        ss_dir = os.path.join(self.project_dir, "screenshots")

        # Point all slots to the project screenshots dir
        for card in self.channel_cards:
            prefix = "my" if card.card_type == "my" else f"comp{card.index}"
            for slot in card.slots:
                slot.save_to_dir(ss_dir, prefix)

        self.log(f"Проект создан: {os.path.basename(self.project_dir)}", "ok")
        self._refresh_projects()

    def _on_save_screenshots(self):
        """Save current screenshots and channel names to project."""
        if not self.project_dir:
            # Auto-create project first
            self._on_create_project()
            if not self.project_dir:
                return

        ss_dir = os.path.join(self.project_dir, "screenshots")
        os.makedirs(ss_dir, exist_ok=True)

        count = 0
        for card in self.channel_cards:
            prefix = "my" if card.card_type == "my" else f"comp{card.index}"
            for slot in card.slots:
                slot.save_to_dir(ss_dir, prefix)
                if slot.has_image():
                    count += 1

        # Save channel names/structure to project state
        channels = self._collect_channels_data()
        save_state(self.project_dir, {"channels": channels})

        self.log(f"Сохранено: {count} скриншотов, {len(channels)} каналов", "ok")

    def _on_run_analysis(self):
        """Validate and run analysis pipeline."""
        if not self.project_dir:
            # Auto-create project first
            self._on_create_project()
            if not self.project_dir:
                return

        # Save everything first
        self._on_save_screenshots()

        # Validate: need at least 1 channel card and 1 screenshot total
        if not self.channel_cards:
            self.log("Добавь хотя бы 1 канал!", "err"); return
        ss_dir = os.path.join(self.project_dir, "screenshots")
        ss_count = len([f for f in os.listdir(ss_dir) if f.endswith(".png")]) if os.path.exists(ss_dir) else 0
        if ss_count == 0:
            self.log("Добавь хотя бы 1 скриншот!", "err"); return

        if not self._ensure_driver(): return
        notes = self.analysis_notes.get("1.0", "end").strip()
        threading.Thread(target=self._run_analysis, args=(notes,), daemon=True).start()

    def _run_analysis(self, notes=""):
        try:
            if self._check_stop(): return
            from core import run_analysis_pipeline
            self.log("Анализ...", "step")
            r = run_analysis_pipeline(self.driver, project_dir=self.project_dir,
                log=self.log, stop_check=self._check_stop, language=self.project_language,
                user_notes=notes)
            if self._check_stop(): return
            if r[0] is not None:
                self.ideas, self.my_popular_path, self.tab_handles = r
                self._refresh_projects()
                if self.ideas:
                    self.log(f"{len(self.ideas)} идей!", "done")
                    play_sound("ideas_ready")
                    self.after(500, self._open_ideas_picker)
        except Exception as e:
            self.log(f"Ошибка: {e}", "err"); import traceback; self.log(traceback.format_exc())

    # ══════════════════════════════════════════════════════════
    # IDEAS PICKER (select which ideas to work on)
    # ══════════════════════════════════════════════════════════
    def _open_ideas_picker(self):
        self._safe_delete_tab("Выбор идей")
        tab=self.tv.add("Выбор идей");self.tv.set("Выбор идей")

        ctk.CTkLabel(tab,text="Выбери 2-5 идей — для каждой создастся вкладка",
            font=ctk.CTkFont(size=15,weight="bold"),text_color=T).pack(anchor="w",padx=12,pady=(8,4))

        sc=ctk.CTkScrollableFrame(tab,fg_color="transparent");sc.pack(fill="both",expand=True,padx=8,pady=4)
        self.idea_cbs=[]
        sel_t={i.get("title","") for i in self.selected_ideas}

        for i,idea in enumerate(self.ideas):
            top5=i<5
            # Card colors by tier
            if i<3: bc=S; tier_bg="#0e2529"     # top 3 — teal
            elif i<5: bc=G; tier_bg="#241d3a"    # 4-5 — gold
            else: bc=A; tier_bg=BC               # 6+ — purple

            cd=ctk.CTkFrame(sc,fg_color=tier_bg,corner_radius=12,border_width=2,border_color=bc)
            cd.pack(fill="x",pady=5)

            # ── Top bar: checkbox + rank badge + confidence + thumb text ──
            top_bar=ctk.CTkFrame(cd,fg_color="transparent");top_bar.pack(fill="x",padx=12,pady=(10,0))
            v=ctk.BooleanVar(value=idea.get("title","") in sel_t)
            ctk.CTkCheckBox(top_bar,text="",variable=v,width=24,
                checkbox_width=22,checkbox_height=22,fg_color=bc,hover_color=bc,
                command=self._update_idea_count).pack(side="left",padx=(0,8))
            # Rank badge
            rank_num=idea.get("number",i+1)
            ctk.CTkLabel(top_bar,text=f" {rank_num} ",font=ctk.CTkFont(size=16,weight="bold"),
                fg_color=bc,corner_radius=6,text_color="#100c1a",width=34,height=28).pack(side="left",padx=(0,10))
            # Confidence pill
            conf=idea.get("confidence","")
            if conf:
                conf_map={"очень высокий":(S,"#0e2529"),"высокий":("#12b886","#0e2618"),"средний":(G,"#221b36")}
                cc,cbg=conf_map.get(conf.lower(),(TD,BI))
                ctk.CTkLabel(top_bar,text=f" {conf.upper()} ",font=ctk.CTkFont(size=10,weight="bold"),
                    fg_color=cbg,text_color=cc,corner_radius=10,height=22).pack(side="left",padx=(0,8))
            # Thumb text pill
            thumb=idea.get("thumb_text","")
            if thumb:
                ctk.CTkLabel(top_bar,text=f'  {thumb}  ',font=ctk.CTkFont(size=11,weight="bold"),
                    fg_color="#16281e",text_color=G,corner_radius=8,height=24).pack(side="right")
                ctk.CTkLabel(top_bar,text="ПРЕВЬЮ:",font=ctk.CTkFont(size=9),
                    text_color=TD).pack(side="right",padx=(0,4))

            # Thumb text reasoning
            thumb_reason=idea.get("thumb_text_reasoning","")
            if thumb_reason:
                tr_frame=ctk.CTkFrame(cd,fg_color="#16281e",corner_radius=6)
                tr_frame.pack(fill="x",padx=12,pady=(4,0))
                ctk.CTkLabel(tr_frame,text=f"ПОЧЕМУ \"{thumb}\":",font=ctk.CTkFont(size=9,weight="bold"),
                    text_color=G).pack(anchor="w",padx=8,pady=(4,0))
                ctk.CTkLabel(tr_frame,text=thumb_reason,font=ctk.CTkFont(size=10),
                    text_color="#82c79c",wraplength=680,justify="left",anchor="w"
                    ).pack(fill="x",padx=8,pady=(2,6))

            # ── Main title (editable) ──
            te=ctk.CTkEntry(cd,height=34,fg_color="#1a1430",border_color=bc,border_width=1,
                font=ctk.CTkFont(size=14,weight="bold"),text_color="#ffffff")
            te.pack(fill="x",padx=12,pady=(8,0))
            te.insert(0,idea.get("title",""))

            # ── Russian translation ──
            title_ru=idea.get("title_ru","")
            if title_ru:
                ctk.CTkLabel(cd,text=f"  {title_ru}",font=ctk.CTkFont(size=11),
                    text_color="#9089b3",anchor="w").pack(fill="x",padx=12,pady=(2,0))

            # ── Alt titles ──
            alt1=idea.get("title_alt1",""); alt2=idea.get("title_alt2","")
            if alt1 or alt2:
                alt_frame=ctk.CTkFrame(cd,fg_color="#1a1330",corner_radius=6)
                alt_frame.pack(fill="x",padx=12,pady=(6,0))
                ctk.CTkLabel(alt_frame,text="ВАРИАНТЫ:",font=ctk.CTkFont(size=9,weight="bold"),
                    text_color="#6b6193").pack(anchor="w",padx=8,pady=(4,0))
                if alt1:
                    ctk.CTkLabel(alt_frame,text=f"  {alt1}",font=ctk.CTkFont(size=11),
                        text_color="#b3abd6",anchor="w").pack(fill="x",padx=8,pady=(1,0))
                if alt2:
                    ctk.CTkLabel(alt_frame,text=f"  {alt2}",font=ctk.CTkFont(size=11),
                        text_color="#b3abd6",anchor="w").pack(fill="x",padx=8,pady=(1,4))

            # ── Analysis block ──
            analysis=idea.get("analysis","")
            if analysis:
                an_frame=ctk.CTkFrame(cd,fg_color="#1a1330",corner_radius=6)
                an_frame.pack(fill="x",padx=12,pady=(8,0))
                ctk.CTkLabel(an_frame,text="ПОЧЕМУ ВЫСТРЕЛИТ:",font=ctk.CTkFont(size=9,weight="bold"),
                    text_color=S).pack(anchor="w",padx=10,pady=(6,0))
                ctk.CTkLabel(an_frame,text=analysis,font=ctk.CTkFont(size=11),
                    text_color="#c3bce0",wraplength=680,justify="left",anchor="w"
                    ).pack(fill="x",padx=10,pady=(3,8))

            # ── Scene or Objects ──
            scene_text=idea.get("scene","")
            objs=idea.get("objects",[])
            if scene_text:
                sc_frame=ctk.CTkFrame(cd,fg_color="#120e1e",corner_radius=6)
                sc_frame.pack(fill="x",padx=12,pady=(8,10))
                ctk.CTkLabel(sc_frame,text="СЦЕНА ПРЕВЬЮ:",
                    font=ctk.CTkFont(size=9,weight="bold"),text_color="#6b6193"
                    ).pack(anchor="w",padx=10,pady=(6,2))
                ctk.CTkLabel(sc_frame,text=scene_text,font=ctk.CTkFont(size=10),
                    text_color="#8b7ea8",wraplength=680,justify="left",anchor="w"
                    ).pack(fill="x",padx=10,pady=(2,6))
            elif objs:
                obj_frame=ctk.CTkFrame(cd,fg_color="#120e1e",corner_radius=6)
                obj_frame.pack(fill="x",padx=12,pady=(8,10))
                ctk.CTkLabel(obj_frame,text=f"ОБЪЕКТЫ ({len(objs)}):",
                    font=ctk.CTkFont(size=9,weight="bold"),text_color="#6b6193"
                    ).pack(anchor="w",padx=10,pady=(6,2))
                # Two-column grid
                grid=ctk.CTkFrame(obj_frame,fg_color="transparent")
                grid.pack(fill="x",padx=8,pady=(0,6))
                grid.columnconfigure(0,weight=1); grid.columnconfigure(1,weight=1)
                for j,obj in enumerate(objs):
                    row=j//2; col=j%2
                    ctk.CTkLabel(grid,text=f"{j+1}.  {obj}",font=ctk.CTkFont(size=10),
                        text_color="#8b7ea8",anchor="w").grid(row=row,column=col,sticky="w",padx=(4,12),pady=1)

            # Hidden description entry for compat
            de=ctk.CTkEntry(cd,height=0,fg_color=tier_bg,border_width=0,text_color=tier_bg,font=ctk.CTkFont(size=1))
            de.pack(); de.pack_forget()
            de.insert(0,idea.get("description","")[:200])

            self.idea_cbs.append((v,te,de,idea))

        btn_row=ctk.CTkFrame(tab,fg_color="transparent");btn_row.pack(fill="x",padx=12,pady=(4,8))
        self.idea_confirm_btn=ctk.CTkButton(btn_row,text=self._idea_btn_text(),height=38,fg_color=G,hover_color="#7c3aed",
            text_color="#15101f",font=ctk.CTkFont(size=13,weight="bold"),command=self._on_ideas_confirmed)
        self.idea_confirm_btn.pack(side="left",fill="x",expand=True,padx=(0,4))
        ctk.CTkButton(btn_row,text="ЕЩЁ ИДЕИ",width=140,height=38,fg_color=S,hover_color="#12b886",
            text_color="#15101f",font=ctk.CTkFont(size=12,weight="bold"),command=self._on_more_ideas
        ).pack(side="right",padx=(0,4))
        ctk.CTkButton(btn_row,text="↻ ПЕРЕГЕНЕРИРОВАТЬ",width=200,height=38,fg_color=E,hover_color="#e11d48",
            text_color=T,font=ctk.CTkFont(size=12,weight="bold"),command=self._on_regen_ideas
        ).pack(side="right")

    def _idea_btn_text(self):
        n=sum(1 for v,*_ in self.idea_cbs if v.get())
        return f"СОЗДАТЬ ВКЛАДКИ ДЛЯ ВЫБРАННЫХ ({n})" if n else "СОЗДАТЬ ВКЛАДКИ ДЛЯ ВЫБРАННЫХ"

    def _update_idea_count(self):
        if hasattr(self,'idea_confirm_btn'):
            self.idea_confirm_btn.configure(text=self._idea_btn_text())

    def _on_more_ideas(self):
        if not self._ensure_driver(): return
        self.log("Запрашиваем сильные идеи на основе анализа конкурентов...", "step")
        threading.Thread(target=self._run_more_ideas, daemon=True).start()

    def _run_more_ideas(self):
        try:
            from core import request_more_ideas
            new_ideas = request_more_ideas(
                self.driver, self.tab_handles, self.project_dir,
                log=self.log, stop_check=self._check_stop, language=self.project_language
            )
            if self._check_stop(): return
            if new_ideas:
                old_count = len(self.ideas)
                self.ideas.extend(new_ideas)
                self.log(f"+{len(new_ideas)} идей (всего {len(self.ideas)})", "done")
                play_sound("ideas_ready")
                self.after(500, self._open_ideas_picker)
            else:
                self.log("Не удалось получить идеи", "err")
        except Exception as e:
            self.log(f"Ошибка: {e}", "err")
            import traceback; self.log(traceback.format_exc())

    def _on_regen_ideas(self):
        if not self._ensure_driver(): return
        self.log("Перегенерация идей...", "step")
        threading.Thread(target=self._run_regen_ideas, daemon=True).start()

    def _run_regen_ideas(self):
        try:
            from core import regenerate_ideas
            new_ideas = regenerate_ideas(
                self.driver, self.tab_handles, self.project_dir,
                log=self.log, stop_check=self._check_stop, language=self.project_language
            )
            if self._check_stop(): return
            if new_ideas:
                old_count = len(self.ideas)
                self.ideas.extend(new_ideas)
                self.log(f"+{len(new_ideas)} идей (всего {len(self.ideas)})", "done")
                self.after(500, self._open_ideas_picker)
            else:
                self.log("Не удалось получить идеи", "err")
        except Exception as e:
            self.log(f"Ошибка: {e}", "err")
            import traceback; self.log(traceback.format_exc())

    def _on_ideas_confirmed(self):
        sel=[]
        for v,te,de,orig in self.idea_cbs:
            if v.get():
                idea=dict(orig)
                t=te.get().strip()
                if t: idea["title"]=t
                sel.append(idea)
        if not sel: self.log("Выбери хотя бы 1!","err");return
        if len(sel)>10: self.log("Максимум 10!","err");return
        self.selected_ideas=sel
        save_state(self.project_dir,{"selected_ideas":sel})
        self.log(f"Выбрано {len(sel)} идей","ok")
        self._safe_delete_tab("Выбор идей")

        for i,idea in enumerate(sel):
            self._create_idea_tab_lazy(i,idea)
        self.tv.set("Идея 1")
        self._on_tab_changed()

    # ══════════════════════════════════════════════════════════
    # PER-IDEA TAB — titles + thumbnails + research all inside
    # ══════════════════════════════════════════════════════════
    STEPS = [
        ("thumbs", "Превью"),
        ("research", "Ресёрч"),
        ("script", "Текст"),
    ]

    def _create_idea_tab_lazy(self, idx, idea):
        """Create an empty tab — content loaded on first selection."""
        name=f"Идея {idx+1}"
        self._safe_delete_tab(name)
        tab=self.tv.add(name)
        idea["_tab"]=tab; idea["_idx"]=idx
        idea["_tab_loaded"]=False
        if not hasattr(self,"_tab_change_bound"):
            self._tab_change_bound=True
            self.tv.configure(command=self._on_tab_changed)

    def _on_tab_changed(self, *args):
        """Load tab content on first selection."""
        current=self.tv.get()
        if not hasattr(self,"selected_ideas"): return
        for idea in self.selected_ideas:
            idx=idea.get("_idx",0)
            if f"Идея {idx+1}"==current and not idea.get("_tab_loaded"):
                self._open_idea_tab(idx,idea)
                break

    def _open_idea_tab(self, idx, idea):
        name=f"Идея {idx+1}"
        tab=idea.get("_tab")
        if not tab:
            self._safe_delete_tab(name)
            tab=self.tv.add(name)
            idea["_tab"]=tab
        idea["_idx"]=idx; idea["_tab_loaded"]=True
        idea["_tab"]=tab; idea["_idx"]=idx

        main_scroll=ctk.CTkScrollableFrame(tab,fg_color="transparent")
        main_scroll.pack(fill="both",expand=True,padx=6,pady=4)

        # ── Card 1: Idea (always visible, editable) ──
        c1=ctk.CTkFrame(main_scroll,fg_color=BC,corner_radius=10,border_width=2,border_color=G)
        c1.pack(fill="x",pady=(0,4))

        h1=ctk.CTkFrame(c1,fg_color="transparent");h1.pack(fill="x",padx=10,pady=(8,4))
        ctk.CTkLabel(h1,text=f"ИДЕЯ #{idx+1}",font=ctk.CTkFont(size=14,weight="bold"),
            fg_color=G,corner_radius=5,text_color="#15101f",height=26).pack(side="left",padx=(0,8))
        ctk.CTkButton(h1,text="Удалить идею",width=100,height=24,fg_color=E,hover_color="#e11d48",
            font=ctk.CTkFont(size=10),text_color=T,
            command=lambda i=idx,n=name:self._delete_idea(i,n)).pack(side="right")

        # Title variants (main + alts) — radio selection
        ctk.CTkLabel(c1,text="Названия (выбери или редактируй):",font=ctk.CTkFont(size=11),text_color=TD).pack(anchor="w",padx=10,pady=(0,2))
        titles_frame=ctk.CTkFrame(c1,fg_color="transparent");titles_frame.pack(fill="x",padx=10,pady=(0,4))
        title_var=ctk.IntVar(value=0)
        idea["_title_var"]=title_var
        idea["_title_entries"]=[]

        all_titles=[idea.get("title",""),idea.get("title_alt1",""),idea.get("title_alt2","")]
        # Also include manually chosen titles if present
        for ct in idea.get("_chosen_titles",[]):
            if ct not in all_titles: all_titles.append(ct)
        all_titles=[t for t in all_titles if t]
        if not all_titles: all_titles=[""]

        for ti,t in enumerate(all_titles):
            tr=ctk.CTkFrame(titles_frame,fg_color="transparent");tr.pack(fill="x",pady=1)
            ctk.CTkRadioButton(tr,text="",variable=title_var,value=ti,
                fg_color=S,hover_color="#12b886",width=20).pack(side="left",padx=(0,4))
            te=ctk.CTkEntry(tr,height=28,fg_color=BI,border_color="#40315f",
                font=ctk.CTkFont(size=12,weight="bold"),text_color=T)
            te.pack(side="left",fill="x",expand=True)
            te.insert(0,t)
            idea["_title_entries"].append(te)

        # Title RU (read-only display)
        title_ru=idea.get("title_ru","")
        if title_ru:
            ctk.CTkLabel(c1,text=f"RU: {title_ru}",font=ctk.CTkFont(size=10),
                text_color=TD,anchor="w").pack(fill="x",padx=12,pady=(0,2))

        # Thumb text
        ctk.CTkLabel(c1,text="Текст на превью:",font=ctk.CTkFont(size=11),text_color=TD).pack(anchor="w",padx=10,pady=(2,2))
        te_thumb=ctk.CTkEntry(c1,height=28,fg_color=BI,border_color="#40315f",
            font=ctk.CTkFont(size=12,weight="bold"),text_color=G)
        te_thumb.pack(fill="x",padx=10,pady=(0,4))
        te_thumb.insert(0,idea.get("thumb_text",""))
        idea["_thumb_text_entry"]=te_thumb
        idea["_title_entry"]=idea["_title_entries"][0] if idea["_title_entries"] else None

        # Description / Analysis
        ctk.CTkLabel(c1,text="Анализ:",font=ctk.CTkFont(size=11),text_color=TD).pack(anchor="w",padx=10,pady=(0,2))
        de=ctk.CTkTextbox(c1,height=60,fg_color=BI,text_color=TD,font=ctk.CTkFont(size=11),corner_radius=6)
        de.pack(fill="x",padx=10,pady=(0,4))
        de.insert("1.0",idea.get("analysis","") or idea.get("description",""))
        idea["_desc_entry"]=de

        # Scene / Objects
        scene=idea.get("scene","")
        if scene:
            ctk.CTkLabel(c1,text="Сцена для превью:",font=ctk.CTkFont(size=11),text_color=TD).pack(anchor="w",padx=10,pady=(0,2))
            oe=ctk.CTkTextbox(c1,height=80,fg_color=BI,text_color=TD,font=ctk.CTkFont(size=11),corner_radius=6)
            oe.pack(fill="x",padx=10,pady=(0,8))
            oe.insert("1.0",scene)
        else:
            ctk.CTkLabel(c1,text="Объекты для превью:",font=ctk.CTkFont(size=11),text_color=TD).pack(anchor="w",padx=10,pady=(0,2))
            oe=ctk.CTkTextbox(c1,height=100,fg_color=BI,text_color=TD,font=ctk.CTkFont(size=11),corner_radius=6)
            oe.pack(fill="x",padx=10,pady=(0,8))
            obj_list=idea.get("objects",[])
            if obj_list:
                oe.insert("1.0","\n".join(obj_list))
        idea["_objects_entry"]=oe

        # Save button for the idea card
        ctk.CTkButton(c1,text="СОХРАНИТЬ ИЗМЕНЕНИЯ",height=28,fg_color="#2f6d5a",hover_color="#3a8770",
            text_color="#e0f7ee",font=ctk.CTkFont(size=10),
            command=lambda idea=idea:self._save_idea_card(idea)).pack(fill="x",padx=10,pady=(0,8))

        # ── Progress bar with clickable steps ──
        prog=ctk.CTkFrame(main_scroll,fg_color=BC,corner_radius=8);prog.pack(fill="x",pady=(0,4))
        idea["_step_labels"]={}; idea["_step_btns"]={}
        pr=ctk.CTkFrame(prog,fg_color="transparent");pr.pack(fill="x",padx=8,pady=6)

        for si,(key,label) in enumerate(self.STEPS):
            sf=ctk.CTkFrame(pr,fg_color="transparent");sf.pack(side="left",fill="x",expand=True,padx=2)
            # Clickable step label — shows content when clicked
            sl=ctk.CTkButton(sf,text=f"○ {label}",font=ctk.CTkFont(size=12,weight="bold"),
                text_color=TD,fg_color="transparent",hover_color="#292048",height=28,
                command=lambda k=key,idea=idea:self._show_step_content(idea,k))
            sl.pack(side="left",padx=(0,2))
            idea["_step_labels"][key]=sl
            # Redo button
            rb=ctk.CTkButton(sf,text="↻",width=24,height=22,fg_color="#444",hover_color=AH,
                font=ctk.CTkFont(size=11),text_color=TD,
                command=lambda k=key,idea=idea:self._redo_step(idea,k))
            rb.pack(side="left"); rb.pack_forget()
            idea["_step_btns"][key]=rb
            if si<len(self.STEPS)-1:
                ctk.CTkLabel(pr,text="→",font=ctk.CTkFont(size=12),text_color=TD).pack(side="left",padx=3)

        # ── Permanent action buttons (always visible, not replaced by step content) ──
        perm_btns=ctk.CTkFrame(main_scroll,fg_color=BC,corner_radius=8)
        perm_btns.pack(fill="x",pady=(0,4))
        pb_row=ctk.CTkFrame(perm_btns,fg_color="transparent");pb_row.pack(fill="x",padx=6,pady=6)
        ctk.CTkButton(pb_row,text="▶ Превью",height=30,fg_color=A,hover_color=AH,
            font=ctk.CTkFont(size=11,weight="bold"),
            command=lambda idea=idea:self._start_idea_thumbs_from_card(idea)).pack(side="left",fill="x",expand=True,padx=(0,3))
        ctk.CTkButton(pb_row,text="▶ Сценарий",height=30,fg_color="#fb7185",hover_color="#e11d48",
            font=ctk.CTkFont(size=11,weight="bold"),
            command=lambda idea=idea:self._start_idea_script(idea)).pack(side="left",fill="x",expand=True,padx=(0,3))
        ctk.CTkButton(pb_row,text="🔗 Привязать вкладку",height=30,fg_color="#655d80",hover_color="#241d34",
            font=ctk.CTkFont(size=10),
            command=lambda idea=idea:self._attach_tab_to_idea(idea)).pack(side="left",fill="x",expand=True,padx=(0,3))

        pb_row2=ctk.CTkFrame(perm_btns,fg_color="transparent");pb_row2.pack(fill="x",padx=6,pady=(0,6))
        ctk.CTkButton(pb_row2,text="▶▶ Все превью",height=30,fg_color=S,hover_color="#12b886",
            text_color="#15101f",font=ctk.CTkFont(size=11,weight="bold"),
            command=self._start_all_thumbs).pack(side="left",fill="x",expand=True,padx=(0,3))
        ctk.CTkButton(pb_row2,text="▶▶ Все ресёрчи",height=30,fg_color="#fb7185",hover_color="#e11d48",
            text_color=T,font=ctk.CTkFont(size=11,weight="bold"),
            command=self._start_all_research).pack(side="left",fill="x",expand=True,padx=(0,3))
        ctk.CTkButton(pb_row2,text="▶▶ Все сценарии",height=30,fg_color=G,hover_color="#7c3aed",
            text_color="#15101f",font=ctk.CTkFont(size=11,weight="bold"),
            command=self._start_all_scripts_parallel).pack(side="left",fill="x",expand=True)

        # ── Content area (changes per step) ──
        content=ctk.CTkFrame(main_scroll,fg_color="transparent")
        content.pack(fill="both",expand=True,pady=(0,4))
        idea["_content"]=content

        # Restore step states from saved data
        if idea.get("_step_done_thumbs"):
            self._set_step(idea,"thumbs","done")
            if idea.get("_chosen_thumbs"):
                self.after(0,lambda idea=idea:self._show_chosen_thumbs(idea))
            elif idea.get("_generated_thumbs"):
                self._show_thumbs_in_tab(idea,idea["_generated_thumbs"])
        if idea.get("_step_done_research"):
            self._set_step(idea,"research","done")
            if idea.get("_research_text"):
                self._show_research_in_tab(idea)
        if idea.get("_step_done_script"):
            self._set_step(idea,"script","done")

    def _show_step_content(self,idea,step_key):
        """Show saved content + manual import for any step."""
        if step_key=="thumbs":
            if idea.get("_chosen_thumbs"):
                self._show_chosen_thumbs(idea)
            elif idea.get("_generated_thumbs"):
                self._show_thumbs_in_tab(idea,idea["_generated_thumbs"])
        elif step_key=="research":
            self._show_research_in_tab(idea)
        elif step_key=="script":
            self._show_script_in_tab(idea)

    def _show_manual_titles(self,idea):
        """Manual title entry — user can paste titles directly."""
        def _do():
            content=idea["_content"]
            for w in content.winfo_children(): w.destroy()
            ctk.CTkLabel(content,text="Названия — добавь вручную",
                font=ctk.CTkFont(size=14,weight="bold"),text_color=T).pack(anchor="w",padx=8,pady=(8,4))
            ctk.CTkLabel(content,text="Впиши названия (по одному на строку):",
                font=ctk.CTkFont(size=11),text_color=TD).pack(anchor="w",padx=8)
            tb=ctk.CTkTextbox(content,height=120,fg_color=BI,text_color=T,
                font=ctk.CTkFont(size=12),corner_radius=6)
            tb.pack(fill="x",padx=8,pady=(4,8))
            # Pre-fill existing
            for t in idea.get("_chosen_titles",[]):
                tb.insert("end",t+"\n")
            ctk.CTkButton(content,text="СОХРАНИТЬ НАЗВАНИЯ",height=36,fg_color=G,hover_color="#7c3aed",
                text_color="#15101f",font=ctk.CTkFont(size=12,weight="bold"),
                command=lambda:self._save_manual_titles(idea,tb)).pack(fill="x",padx=8,pady=(0,8))
        self.after(0,_do)

    def _save_manual_titles(self,idea,tb):
        lines=[l.strip() for l in tb.get("1.0","end").strip().split("\n") if l.strip()]
        if not lines: self.log("Пусто!","err"); return
        idea["_chosen_titles"]=lines
        idea["_step_done_titles"]=True
        self._save_idea_data(idea)
        self._set_step(idea,"titles","done")
        self.log(f"Сохранено {len(lines)} названий вручную","ok")
        from stats import format_report_titles
        format_report_titles(lines,log=self.log)

    def _show_research_in_tab(self,idea):
        """Show research + option to edit/replace."""
        def _do():
            content=idea["_content"]
            for w in content.winfo_children(): w.destroy()
            ctk.CTkLabel(content,text="Исследование",font=ctk.CTkFont(size=14,weight="bold"),
                text_color=T).pack(anchor="w",padx=8,pady=(8,4))

            existing=idea.get("_research_text","")
            tb=ctk.CTkTextbox(content,fg_color=BI,text_color=T,font=ctk.CTkFont(size=11),
                corner_radius=6,height=350)
            tb.pack(fill="both",expand=True,padx=8,pady=4)
            if existing:
                tb.insert("1.0",existing)
                words=len(existing.split())
                ctk.CTkLabel(content,text=f"{words:,} слов / {len(existing):,} ch",
                    font=ctk.CTkFont(size=10),text_color=TD).pack(anchor="w",padx=8)

            bf=ctk.CTkFrame(content,fg_color="transparent")
            bf.pack(fill="x",padx=8,pady=(4,8))
            ctk.CTkButton(bf,text="СОХРАНИТЬ / ОБНОВИТЬ",height=34,fg_color=G,hover_color="#7c3aed",
                text_color="#15101f",font=ctk.CTkFont(size=12,weight="bold"),
                command=lambda:self._save_manual_research(idea,tb)).pack(side="left",fill="x",expand=True,padx=(0,4))
            ctk.CTkButton(bf,text="Скопировать промпт",height=34,fg_color=AMB,hover_color="#c78d2f",
                text_color="#2a1e08",font=ctk.CTkFont(size=11),command=lambda:self._copy_research_prompt(idea)
                ).pack(side="right")
        self.after(0,_do)

    def _save_manual_research(self,idea,tb):
        from datetime import datetime
        text=tb.get("1.0","end").strip()
        if len(text)<100: self.log("Слишком мало текста!","err"); return

        video_dir=idea.get("_video_dir","")
        if not video_dir:
            idx=idea.get("_idx",0); safe=idea.get("title","")[:50]
            safe="".join(c for c in safe if c.isalnum() or c in " _-").strip()
            video_dir=os.path.join(self.project_dir,f"video_{idx+1}_{safe}")
            os.makedirs(video_dir,exist_ok=True)
            idea["_video_dir"]=video_dir

        rp=os.path.join(video_dir,"research.md")
        with open(rp,"w",encoding="utf-8") as f:
            f.write(f"# Исследование: {idea.get('title','')}\n\n")
            f.write(f"**Дата:** {datetime.now():%Y-%m-%d %H:%M}\n\n---\n\n")
            f.write(text)

        idea["_research_text"]=text; idea["_research_path"]=rp
        idea["_step_done_research"]=True
        self._save_idea_data(idea)
        self._set_step(idea,"research","done")
        words=len(text.split())
        self.log(f"Ресёрч сохранен: {words:,} слов","ok")

    def _show_script_in_tab(self,idea):
        """Show script files + manual import for draft/review/final."""
        def _do():
            content=idea["_content"]
            for w in content.winfo_children(): w.destroy()
            ctk.CTkLabel(content,text="Сценарий — просмотр и импорт",
                font=ctk.CTkFont(size=14,weight="bold"),text_color=T).pack(anchor="w",padx=8,pady=(8,4))

            # Each section: label + textbox + save
            script_fname=self._script_filename(idea)
            sections=[
                ("Черновик","script_draft.md","_script_draft"),
                ("Рецензия","script_review.md","_script_review"),
                ("Финальный сценарий",script_fname,"_script_final"),
            ]
            idea["_script_textboxes"]={}
            for label,fname,key in sections:
                ctk.CTkLabel(content,text=label,font=ctk.CTkFont(size=12,weight="bold"),
                    text_color=G).pack(anchor="w",padx=8,pady=(6,2))
                tb=ctk.CTkTextbox(content,height=150,fg_color=BI,text_color=T,
                    font=ctk.CTkFont(size=10),corner_radius=6)
                tb.pack(fill="x",padx=8,pady=(0,2))
                # Load existing — prefer video_dir, fallback to project_dir
                # For final script: also check legacy script_final.md
                vd=idea.get("_video_dir","")
                loaded=False
                for try_fname in ([fname,"script_final.md"] if key=="_script_final" else [fname]):
                    fp=os.path.join(vd,try_fname) if vd and os.path.exists(os.path.join(vd,try_fname)) else os.path.join(self.project_dir,try_fname)
                    if os.path.exists(fp):
                        with open(fp,"r",encoding="utf-8") as f: tb.insert("1.0",f.read())
                        loaded=True; break
                if not loaded and idea.get(key):
                    tb.insert("1.0",idea[key])
                idea["_script_textboxes"][key]=tb

            bf=ctk.CTkFrame(content,fg_color="transparent")
            bf.pack(fill="x",padx=8,pady=(8,8))

            ctk.CTkButton(bf,text="СОХРАНИТЬ ВСЁ",height=36,fg_color=G,hover_color="#7c3aed",
                text_color="#15101f",font=ctk.CTkFont(size=12,weight="bold"),
                command=lambda:self._save_manual_scripts(idea)).pack(side="left",fill="x",expand=True,padx=(0,4))

            ctk.CTkButton(bf,text="Продолжить с рецензии →",height=36,fg_color=S,hover_color="#12b886",
                text_color="#15101f",font=ctk.CTkFont(size=11,weight="bold"),
                command=lambda:self._continue_script_from_review(idea)).pack(side="right",padx=(0,4))

            ctk.CTkButton(bf,text="Продолжить с финала →",height=36,fg_color=A,hover_color=AH,
                font=ctk.CTkFont(size=11),
                command=lambda:self._continue_script_from_final(idea)).pack(side="right")

            idx=idea.get("_idx",0)
            self.tv.set(f"Идея {idx+1}")
        self.after(0,_do)

    def _save_manual_scripts(self,idea):
        """Save all script textboxes to files."""
        from stats import format_report_script
        tbs=idea.get("_script_textboxes",{})
        save_dir=idea.get("_video_dir","") or self.project_dir
        files={"_script_draft":"script_draft.md","_script_review":"script_review.md","_script_final":self._script_filename(idea)}
        for key,fname in files.items():
            tb=tbs.get(key)
            if tb:
                text=tb.get("1.0","end").strip()
                if text:
                    with open(os.path.join(save_dir,fname),"w",encoding="utf-8") as f:
                        f.write(text)
                    idea[key]=text

        final=idea.get("_script_final","")
        if final and len(final)>100:
            idea["_step_done_script"]=True
            self._set_step(idea,"script","done")
        self._save_idea_data(idea)
        self.log("Сценарии сохранены","ok")
        draft=idea.get("_script_draft","")
        review=idea.get("_script_review","")
        format_report_script(draft,review,final,log=self.log)

    def _continue_script_from_review(self,idea):
        """User has draft+review, send review to Claude for final version."""
        tbs=idea.get("_script_textboxes",{})
        draft_tb=tbs.get("_script_draft"); review_tb=tbs.get("_script_review")
        draft=draft_tb.get("1.0","end").strip() if draft_tb else ""
        review=review_tb.get("1.0","end").strip() if review_tb else ""
        if not draft or not review:
            self.log("Заполни черновик и рецензию!","err"); return
        # Save first — to video_dir if available
        save_dir=idea.get("_video_dir","") or self.project_dir
        with open(os.path.join(save_dir,"script_draft.md"),"w",encoding="utf-8") as f: f.write(draft)
        with open(os.path.join(save_dir,"script_review.md"),"w",encoding="utf-8") as f: f.write(review)
        idea["_script_draft"]=draft; idea["_script_review"]=review
        self._save_idea_data(idea)
        self.log("Отправляем рецензию в Claude для финальной версии...","step")
        if not self._ensure_driver(): return
        threading.Thread(target=self._run_script_from_review,args=(idea,draft,review),daemon=True).start()

    def _run_script_from_review(self,idea,draft,review):
        """Send review back to Claude to get final script."""
        try:
            from core import _safe_navigate,_type_prompt,_send_message,wait_for_responses,find_existing_tabs
            from config import CLAUDE_PROJECT_URL
            from stats import format_report_script

            self._set_step(idea,"script","active")
            if not self.tab_handles:
                self.tab_handles=find_existing_tabs(self.driver,log=self.log)
            ch=self.tab_handles.get("claude")
            if not ch: self.log("Нет вкладки Claude!","err"); return

            msg=f"""Вот рецензия и замечания по сценарию:\n\n{review}\n\nВнеси все необходимые правки и верни ФИНАЛЬНУЮ версию сценария целиком."""

            self.driver.switch_to.window(ch)
            # Use project URL if available
            try:
                self.driver.get(CLAUDE_PROJECT_URL)
                from core import _wait_page_ready
                _wait_page_ready(self.driver,"claude")
            except Exception:
                _safe_navigate(self.driver,"claude",self.log)

            _type_prompt(self.driver,msg,"claude",self.log)
            _send_message(self.driver,"claude",self.log)
            self.log("Отправлено, ждём финальный сценарий...","wait")

            final=wait_for_responses(self.driver,{"claude":ch},self.log,
                stop_check=self._check_stop,long_mode=True).get("claude","")

            if final and len(final)>200:
                save_dir=idea.get("_video_dir","") or self.project_dir
                with open(os.path.join(save_dir,self._script_filename(idea)),"w",encoding="utf-8") as f:
                    f.write(final)
                idea["_script_final"]=final; idea["_step_done_script"]=True
                self._save_idea_data(idea)
                self._set_step(idea,"script","done")
                script_ok=format_report_script(draft,review,final,log=self.log)
                if not script_ok:
                    self.log("Сценарий не прошёл валидацию — СТОП","err")
                    self._set_step(idea,"script","error")
            else:
                self.log("Финальный сценарий слишком короткий","err")
                self._set_step(idea,"script","error")
        except Exception as e:
            self.log(f"Ошибка: {e}","err")
            self._set_step(idea,"script","error")

    def _continue_script_from_final(self,idea):
        """User already has final script — just save and proceed."""
        tbs=idea.get("_script_textboxes",{})
        final_tb=tbs.get("_script_final")
        final=final_tb.get("1.0","end").strip() if final_tb else ""
        if not final or len(final)<100:
            self.log("Вставь финальный сценарий!","err"); return
        save_dir=idea.get("_video_dir","") or self.project_dir
        with open(os.path.join(save_dir,self._script_filename(idea)),"w",encoding="utf-8") as f:
            f.write(final)
        idea["_script_final"]=final; idea["_step_done_script"]=True
        self._save_idea_data(idea); self._set_step(idea,"script","done")
        from stats import format_report_script
        format_report_script("","",final,log=self.log)
        self.log("Финальный сценарий сохранён.","ok")
        try:
            self._assemble_final_folder(idea)
        except Exception as e:
            self.log(f"Ошибка сборки папки: {e} | project_dir={self.project_dir} | video_dir={idea.get('_video_dir','')}","err")

    def _set_step(self,idea,step_key,state):
        """state: 'pending','active','done','error'"""
        icons={"pending":"○","active":"⏳","done":"✓","error":"✗"}
        colors={"pending":TD,"active":G,"done":S,"error":E}
        def _do():
            try:
                _,label=next((k,l) for k,l in self.STEPS if k==step_key)
                sl=idea["_step_labels"][step_key]
                sl.configure(text=f"{icons[state]} {label}",text_color=colors[state])
                rb=idea["_step_btns"][step_key]
                if state in ("done","error"):
                    rb.pack(side="left")
                else:
                    rb.pack_forget()
            except Exception: pass
        self.after(0,_do)

    def _delete_idea(self,idx,tab_name):
        self._safe_delete_tab(tab_name)
        if idx<len(self.selected_ideas):
            removed=self.selected_ideas.pop(idx)
            save_state(self.project_dir,{"selected_ideas":self.selected_ideas})
            self.log(f"Удалена идея: {removed.get('title','')[:40]}","info")
            # Rebuild all idea tabs so indices stay consistent
            for old_i in range(len(self.selected_ideas)+1):
                self._safe_delete_tab(f"Идея {old_i+1}")
            for new_i, idea in enumerate(self.selected_ideas):
                self._open_idea_tab(new_i, idea)

    def _save_idea_data(self, idea, extra=None):
        """Save per-idea data to project.json. Call after EVERY change."""
        idx = str(idea.get("_idx", 0))
        st = load_state(self.project_dir) or {}
        ideas_data = st.get("ideas_data", {})

        data = ideas_data.get(idx, {})
        data["title"] = idea.get("title", "")
        data["title_ru"] = idea.get("title_ru", "")
        data["title_alt1"] = idea.get("title_alt1", "")
        data["title_alt2"] = idea.get("title_alt2", "")
        data["thumb_text"] = idea.get("thumb_text", "")
        data["thumb_text_reasoning"] = idea.get("thumb_text_reasoning", "")
        data["confidence"] = idea.get("confidence", "")
        data["analysis"] = idea.get("analysis", "")
        data["description"] = idea.get("description", "")
        data["objects"] = idea.get("objects", [])
        data["scene"] = idea.get("scene", "")
        data["title_variants"] = idea.get("_title_variants", [])
        data["chosen_titles"] = idea.get("_chosen_titles", [])
        data["generated_thumbs"] = idea.get("_generated_thumbs", [])
        data["chosen_thumbs"] = idea.get("_chosen_thumbs", [])
        data["step_titles"] = idea.get("_step_done_titles", False)
        data["step_thumbs"] = idea.get("_step_done_thumbs", False)
        data["research_text"] = idea.get("_research_text", "")
        data["step_research"] = idea.get("_step_done_research", False)
        data["step_script"] = idea.get("_step_done_script", False)
        data["video_dir"] = idea.get("_video_dir", "")
        data["research_path"] = idea.get("_research_path", "")
        if extra:
            data.update(extra)

        ideas_data[idx] = data
        save_state(self.project_dir, {"ideas_data": ideas_data})

    def _idea_has_real_thumbs(self, idea):
        """Check that idea actually has thumbnail image files on disk, not just a flag."""
        gen = idea.get("_generated_thumbs", [])
        if not gen:
            return False
        for g in gen:
            for p in g.get("prompts", []):
                for img in p.get("images", []):
                    path = img.get("image_path", "")
                    if path and os.path.exists(path) and os.path.getsize(path) > 1024:
                        return True
        return False

    def _start_all_thumbs(self):
        """Generate thumbnails for ideas that don't have them yet."""
        if not self.selected_ideas:
            self.log("Нет выбранных идей!", "err"); return
        # Filter: skip ideas that actually have real thumbnail files
        pending = []
        for idea in self.selected_ideas:
            if idea.get("_step_done_thumbs") and self._idea_has_real_thumbs(idea):
                continue  # truly done
            # Reset false flag if no real files
            if idea.get("_step_done_thumbs"):
                idea["_step_done_thumbs"] = False
                self._save_idea_data(idea)
            pending.append(idea)
        if not pending:
            self.log("Все превью уже сгенерированы!", "info"); return
        if not self._ensure_driver(): return
        # Sync pending ideas from their cards
        for idea in pending:
            self._sync_idea_from_card(idea)
            idea["_chosen_titles"] = [t for t in [idea.get("title",""), idea.get("title_alt1",""), idea.get("title_alt2","")] if t] or [idea.get("title", "")]
            idea["_step_done_titles"] = True
            self._save_idea_data(idea)
        threading.Thread(target=self._run_all_thumbs, args=(pending,), daemon=True).start()

    def _run_all_thumbs(self, pending):
        total = len(pending)
        skipped = len(self.selected_ideas) - total
        if skipped:
            self.log(f"Пропущено {skipped} идей (превью уже готовы)", "info")
        for i, idea in enumerate(pending):
            if self._check_stop(): return
            title = idea.get("title", "")[:40]
            self.log(f"[{i+1}/{total}] Превью: {title}...", "step")
            chosen = [idea.get("title", "")]
            self._set_step(idea, "thumbs", "active")
            gen = self._do_thumbnails(idea, chosen)
            if self._check_stop(): return
            # Check that at least 1 image was actually generated
            has_images = gen and any(
                img for g in gen for p in g.get("prompts", []) for img in p.get("images", [])
            )
            if not has_images:
                self._set_step(idea, "thumbs", "error")
                self.log(f"[{i+1}/{total}] Ошибка генерации (0 картинок)", "err")
                continue
            idea["_generated_thumbs"] = gen
            idea["_step_done_thumbs"] = True
            self._save_idea_data(idea)
            self._set_step(idea, "thumbs", "done")
            self.after(0, lambda idea=idea, gen=gen: self._show_thumbs_in_tab(idea, gen))
            self.log(f"[{i+1}/{total}] Готово", "ok")
        self.log(f"Готово: {total} превью сгенерировано!", "done")
        play_sound("thumbs_done")

    def _start_all_research(self):
        """Run research for all ideas that don't have it yet."""
        if not self.selected_ideas:
            self.log("Нет выбранных идей!", "err"); return

        # Filter: ideas without research
        pending = []
        for idea in self.selected_ideas:
            if idea.get("_step_done_research") or idea.get("_research_text"):
                continue
            # Check file on disk
            video_dir = idea.get("_video_dir", "")
            if video_dir:
                rp = os.path.join(video_dir, "research.md")
                if os.path.exists(rp):
                    continue
            pending.append(idea)

        if not pending:
            self.log("Все ресёрчи уже готовы! Можешь запускать сценарии.", "info"); return
        if not self._ensure_driver(): return

        self.log(f"Ресёрч для {len(pending)} идей...", "step")
        threading.Thread(target=self._run_all_research, args=(pending,), daemon=True).start()

    def _run_all_research(self, pending):
        """
        Research-only pipeline:
        For each idea: open new Claude chat → send research prompt → wait for response → save → close tab.
        """
        from scriptwriter import open_claude_new_chat, _detect_claude_state
        from research import RESEARCH_PROMPT
        from core import (
            _type_prompt, _send_message,
            RESPONSE_SELECTORS, _is_generating,
        )
        from selenium.webdriver.common.by import By
        import time as _time
        import shutil
        import random

        total = len(pending)
        skipped = len(self.selected_ideas) - total
        if skipped:
            self.log(f"Пропущено {skipped} идей (ресёрч уже есть)", "info")

        # Per-idea state: "open_tab" → "wait_research" → "done"
        jobs = {}
        for idea in pending:
            idea_idx = idea.get("_idx", 0)
            idea_title = idea.get("title", "")
            safe_name = "".join(c for c in idea_title if c.isalnum() or c in " _-")[:50].strip()
            video_dir = idea.get("_video_dir", "")
            if not video_dir:
                video_dir = os.path.join(self.project_dir, f"video_{idea_idx+1}_{safe_name}")
                os.makedirs(video_dir, exist_ok=True)
                idea["_video_dir"] = video_dir

            # Copy thumbnails if not done
            for i, thumb in enumerate(idea.get("_chosen_thumbs", [])):
                src = thumb.get("image_path", thumb.get("final_path", ""))
                if src and os.path.exists(src):
                    safe_t = "".join(c for c in thumb.get("title", f"v{i}")
                                     if c.isalnum() or c in " _-")[:40].strip()
                    dst = os.path.join(video_dir, f"thumbnail_{i+1}_{safe_t}.jpg")
                    if not os.path.exists(dst):
                        shutil.copy2(src, dst)

            # Save titles
            chosen_titles = idea.get("_chosen_titles", [])
            titles_path = os.path.join(video_dir, "titles.txt")
            if chosen_titles and not os.path.exists(titles_path):
                with open(titles_path, "w", encoding="utf-8") as f:
                    for t in chosen_titles:
                        f.write(f"{t}\n")

            jobs[id(idea)] = {
                "idea": idea,
                "state": "open_tab",
                "claude_handle": None,
                "last_claude_state": "",
                "video_dir": video_dir,
                "research_stable_count": 0,
                "research_last_text": "",
            }

        # ═══════════════════════════════════════════════
        # PHASE 1: Open tabs + send research prompts
        # ═══════════════════════════════════════════════
        self.log(f"Открываем {total} вкладок Claude...", "step")

        for i, job in enumerate(jobs.values()):
            if self._check_stop(): return
            idea = job["idea"]
            title = idea.get("title", "")[:40]
            self.log(f"[{i+1}/{total}] {title}...", "wait")

            handle = open_claude_new_chat(self.driver, log=self.log)
            if not handle:
                self.log(f"  Не удалось открыть вкладку", "err")
                job["state"] = "error"
                continue
            job["claude_handle"] = handle

            research_prompt = RESEARCH_PROMPT.replace("{idea_title}", idea.get("title", ""))
            try:
                self.driver.switch_to.window(handle)
                # Wait for Claude input field to be ready
                from selenium.webdriver.support.ui import WebDriverWait
                from selenium.webdriver.support import expected_conditions as EC
                try:
                    WebDriverWait(self.driver, 30).until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR, "div[contenteditable='true']"))
                    )
                except Exception:
                    self.log(f"[{title}] Ждём загрузку страницы...", "wait")
                    _time.sleep(5)
                _type_prompt(self.driver, research_prompt, "claude", self.log)
                _send_message(self.driver, "claude", self.log)
                job["state"] = "wait_research"
                self._set_step(idea, "research", "active")
                self.log(f"[{title}] Ресёрч отправлен", "ok")
            except Exception as e:
                self.log(f"[{title}] Ошибка: {e}", "err")
                job["state"] = "error"

            _time.sleep(random.uniform(3, 5))

        active_jobs = {k: v for k, v in jobs.items() if v["state"] not in ("error", "done")}
        if not active_jobs:
            self.log("Ни одна задача не запущена!", "err"); return

        self.log(f"Все отправлено. Патруль: {len(active_jobs)} вкладок...", "step")
        play_sound("attention")

        # ═══════════════════════════════════════════════
        # PHASE 2: PATROL LOOP — wait for research responses
        # ═══════════════════════════════════════════════
        start = _time.time()
        PATROL_INTERVAL = 17
        MAX_TIME = 7200  # 2 hours

        while True:
            if self._check_stop(): break
            elapsed = _time.time() - start
            if elapsed > MAX_TIME:
                self.log("Таймаут 2 часа", "err"); break

            active_jobs = {k: v for k, v in jobs.items() if v["state"] not in ("error", "done")}
            if not active_jobs:
                break

            for job_id, job in list(active_jobs.items()):
                if self._check_stop(): break
                idea = job["idea"]
                title = idea.get("title", "")[:30]

                if job["state"] != "wait_research":
                    continue

                handle = job["claude_handle"]
                if not handle: continue
                try:
                    self.driver.switch_to.window(handle)
                    _time.sleep(1)

                    generating = _is_generating(self.driver, "claude")

                    msgs = self.driver.find_elements(By.CSS_SELECTOR, RESPONSE_SELECTORS["claude"])
                    current_text = msgs[-1].text if msgs else ""

                    if current_text and len(current_text) > 500:
                        if current_text == job["research_last_text"]:
                            if not generating:
                                job["research_stable_count"] += 1
                            else:
                                job["research_stable_count"] = 0
                        else:
                            job["research_stable_count"] = 0
                            job["research_last_text"] = current_text

                        # Done: stable 30s + not generating
                        if job["research_stable_count"] >= 6 and not generating:
                            words = len(current_text.split())
                            self.log(f"[{title}] Ресёрч готов: {words:,} слов", "done")
                            play_sound("success")

                            idea["_research_text"] = current_text
                            idea["_step_done_research"] = True
                            research_path = os.path.join(job["video_dir"], "research.md")
                            with open(research_path, "w", encoding="utf-8") as f:
                                f.write(f"# Исследование: {idea.get('title', '')}\n\n")
                                f.write(f"**Источник:** Claude (авто)\n\n---\n\n")
                                f.write(current_text)
                            idea["_research_path"] = research_path
                            self._save_idea_data(idea)
                            self._set_step(idea, "research", "done")
                            job["state"] = "done"
                            continue

                    # Detect Continue/Retry
                    claude_state = _detect_claude_state(self.driver, 999)
                    if claude_state != job["last_claude_state"]:
                        if claude_state == "continue":
                            self.log(f"[{title}] Continue — нажми!", "wait")
                            play_sound("claude_continue")
                        elif claude_state == "retry":
                            self.log(f"[{title}] Retry — нажми!", "err")
                            play_sound("claude_retry")
                        job["last_claude_state"] = claude_state

                except Exception as e:
                    self.log(f"[{title}] poll: {e}")

            # Status
            active_jobs = {k: v for k, v in jobs.items() if v["state"] not in ("error", "done")}
            if active_jobs:
                e = int(_time.time() - start)
                states = [f"{v['idea'].get('title','')[:20]}={v['state']}" for v in active_jobs.values()]
                self.log(f"[ПАТРУЛЬ {e//60}m{e%60:02d}s] {' | '.join(states)}")
                _time.sleep(PATROL_INTERVAL + random.uniform(-2, 3))

        # ═══════════════════════════════════════════════
        # CLEANUP — close research tabs
        # ═══════════════════════════════════════════════
        for job in jobs.values():
            handle = job.get("claude_handle")
            if handle and handle not in (self.tab_handles or {}).values():
                try:
                    self.driver.switch_to.window(handle)
                    self.driver.close()
                except Exception: pass
        try:
            if self.driver.window_handles:
                self.driver.switch_to.window(self.driver.window_handles[0])
        except Exception: pass

        done_count = sum(1 for j in jobs.values() if j["state"] == "done")
        self.log(f"Ресёрч завершён: {done_count}/{total}", "done")
        play_sound("pipeline_done")
        self._refresh_projects()

    def _start_all_scripts_parallel(self):
        """Generate scripts for all ideas with research — parallel with patrol monitoring."""
        if not self.selected_ideas:
            self.log("Нет выбранных идей!", "err"); return

        # Filter: only ideas with research done but script not done
        pending = []
        for idea in self.selected_ideas:
            if idea.get("_step_done_script"):
                continue
            research = idea.get("_research_text", "")
            if not research:
                idx = idea.get("_idx", 0)
                prefix = f"video_{idx+1}_"
                for d in os.listdir(self.project_dir):
                    if d.startswith(prefix) and os.path.isdir(os.path.join(self.project_dir, d)):
                        rp = os.path.join(self.project_dir, d, "research.md")
                        if os.path.exists(rp):
                            with open(rp, "r", encoding="utf-8") as f:
                                research = f.read()
                            idea["_research_text"] = research
                            break
            if research:
                pending.append(idea)

        if not pending:
            self.log("Нет идей с готовым ресёрчем (или сценарии уже готовы)!", "info"); return
        if not self._ensure_driver(): return

        self.log(f"Параллельная генерация сценариев для {len(pending)} идей...", "step")
        threading.Thread(target=self._run_all_scripts_parallel, args=(pending,), daemon=True).start()

    @staticmethod
    def _match_file_to_idea(filepath, idea_title):
        """Check if downloaded filename matches an idea title.
        Claude names artifacts by title we requested in the prompt."""
        if not idea_title:
            return True
        fname = os.path.basename(filepath).lower()
        # Match significant words (4+ chars) from title against filename
        title_words = [w.lower() for w in idea_title.split() if len(w) >= 4]
        if not title_words:
            return True
        matched = sum(1 for w in title_words if w in fname)
        return matched >= max(1, len(title_words) * 0.5)

    def _scan_downloads_for_script(self, base_snapshot, idea_title, min_words):
        """Return content of a NEW Downloads file (vs base_snapshot) matching this idea
        with >= min_words. Lets the pipeline advance off the actual downloaded file when
        Claude's Download-button detection misses (e.g. under VPN / UI changes)."""
        from scriptwriter import _snapshot_downloads, _read_file
        for fp, mtime in _snapshot_downloads().items():
            if fp in base_snapshot and mtime <= base_snapshot.get(fp, 0):
                continue
            try:
                if os.path.getsize(fp) < 500:
                    continue
            except OSError:
                continue
            content = _read_file(fp)
            if not content or len(content.split()) < min_words:
                continue
            if not self._match_file_to_idea(fp, idea_title):
                continue
            return content
        return None

    def _run_all_scripts_parallel(self, pending):
        """
        Parallel script pipeline with patrol monitoring:
        1. Open N Claude Project tabs, send research to each
        2. Patrol loop: cycle through all tabs every 15-20s, detect states, play sounds
        3. When user clicks Download → pick up file from Downloads → process
        4. Send draft to GPT for review → send review back to Claude → pick up final
        """
        from scriptwriter import (
            open_claude_project_tab, send_draft_to_claude,
            _load_prompt_file, _snapshot_downloads, _read_file,
            _detect_claude_state, _count_download_buttons, clean_description_text,
            build_description_prompt,
        )
        from config import REVIEW_GPT_PROMPT_FILE, DESCRIPTION_CLAUDE_PROMPT_FILE
        from core import _safe_navigate, _type_prompt, _send_message, wait_for_responses, _is_generating
        from selenium.webdriver.common.by import By
        import time as _time
        import random

        total = len(pending)
        skipped = len(self.selected_ideas) - total
        if skipped:
            self.log(f"Пропущено {skipped} идей (сценарии готовы или нет ресёрча)", "info")

        review_prompt = _load_prompt_file(REVIEW_GPT_PROMPT_FILE)
        # SEO-описание под видео (тот же чат Claude после финала). Нет файла = стадия пропускается.
        description_prompt = _load_prompt_file(DESCRIPTION_CLAUDE_PROMPT_FILE)

        # Per-idea state machine
        # States: "sending" → "wait_draft" → "wait_download_draft" → "sending_review" →
        #         "wait_review" → "sending_fixes" → "wait_final" → "wait_download_final" → "done"
        # После того как ВСЕ идеи дошли до "done" (все сценарии готовы), но ДО закрытия
        # вкладок, идёт единый проход SEO-описания в тех же чатах Claude (см. ниже).
        jobs = {}
        for idea in pending:
            jobs[id(idea)] = {
                "idea": idea,
                "state": "sending",
                "claude_handle": None,
                "gpt_handle": None,
                "last_claude_state": "",
                "known_dl_count": 0,
                "dl_snapshot": None,
                "send_snapshot": {},
                "seen_generating": False,
                "idle_streak": 0,
                "ready_alerted": False,
                "draft": None,
                "review": None,
                "video_dir": idea.get("_video_dir", "") or self.project_dir,
            }

        # ═══════════════════════════════════════════════
        # PHASE 1: Open Claude tabs + send research
        # ═══════════════════════════════════════════════
        self.log(f"Открываем {total} вкладок Claude Project...", "step")

        for i, idea in enumerate(pending):
            if self._check_stop(): return
            job = jobs[id(idea)]
            title = idea.get("title", "")[:40]
            self.log(f"[{i+1}/{total}] {title}...", "wait")

            # Check if draft already exists on disk — skip to review
            draft_path = os.path.join(job["video_dir"], "script_draft.md")
            if os.path.exists(draft_path):
                try:
                    with open(draft_path, "r", encoding="utf-8") as f:
                        draft_content = f.read()
                    if len(draft_content.split()) >= 3500:
                        job["draft"] = draft_content
                        idea["_script_draft"] = draft_content
                        # Still need a Claude tab for sending_fixes later
                        handle = open_claude_project_tab(self.driver, log=self.log)
                        if handle:
                            job["claude_handle"] = handle
                            self._set_step(idea, "script", "active")
                            job["known_dl_count"] = _count_download_buttons(self.driver)
                        else:
                            self.log(f"[{title}] Черновик есть, но не удалось открыть Claude", "err")
                            job["state"] = "error"
                            continue
                        job["state"] = "sending_review" if review_prompt else "done"
                        self.log(f"[{title}] Черновик уже есть ({len(draft_content.split()):,} слов), пропускаю генерацию", "done")
                        continue
                except Exception:
                    pass

            handle = open_claude_project_tab(self.driver, log=self.log)
            if not handle:
                self.log(f"  Не удалось открыть вкладку", "err")
                job["state"] = "error"
                self._set_step(idea, "script", "error")
                continue
            job["claude_handle"] = handle
            self._set_step(idea, "script", "active")

            research = idea.get("_research_text", "")
            ok = send_draft_to_claude(self.driver, handle, idea, research, log=self.log, language=self.project_language)
            if ok:
                job["state"] = "wait_draft"
                # Count existing DL buttons AFTER sending (to ignore old ones)
                job["known_dl_count"] = _count_download_buttons(self.driver)
                # Baseline Downloads so we only pick up files saved after this send
                job["send_snapshot"] = _snapshot_downloads()
            else:
                job["state"] = "error"
                self._set_step(idea, "script", "error")

        active_jobs = {k: v for k, v in jobs.items() if v["state"] not in ("error", "done")}
        if not active_jobs:
            self.log("Ни одна задача не запущена!", "err"); return

        self.log(f"Все отправлено. Патруль: {len(active_jobs)} вкладок...", "step")
        play_sound("attention")

        # ═══════════════════════════════════════════════
        # PHASE 2: PATROL LOOP
        # ═══════════════════════════════════════════════
        start = _time.time()
        PATROL_INTERVAL = 17  # seconds between tab checks
        MAX_TIME = 7200  # 2 hours

        while True:
            if self._check_stop(): break
            elapsed = _time.time() - start
            if elapsed > MAX_TIME:
                self.log("Таймаут 2 часа", "err"); break

            # Check if all done
            active_jobs = {k: v for k, v in jobs.items() if v["state"] not in ("error", "done")}
            if not active_jobs:
                break

            for job_id, job in list(active_jobs.items()):
                if self._check_stop(): break
                idea = job["idea"]
                title = idea.get("title", "")[:30]
                state = job["state"]

                # ── States that need Claude tab monitoring ──
                if state in ("wait_draft", "wait_final"):
                    handle = job["claude_handle"]
                    if not handle: continue

                    # Primary signal: the file actually landing in Downloads. Claude's
                    # Download-button detection is unreliable (VPN / UI changes), so we
                    # advance off the downloaded file directly instead of depending on it.
                    min_words = 3500 if state == "wait_draft" else 2500
                    content = self._scan_downloads_for_script(
                        job.get("send_snapshot", {}), idea.get("title", ""), min_words)
                    if content:
                        if state == "wait_draft":
                            job["draft"] = content
                            with open(os.path.join(job["video_dir"], "script_draft.md"), "w", encoding="utf-8") as f:
                                f.write(content)
                            self.log(f"[{title}] Черновик скачан: {len(content.split()):,} слов", "done")
                            play_sound("draft_ready")
                            job["state"] = "sending_review" if review_prompt else "done"
                        else:
                            with open(os.path.join(job["video_dir"], self._script_filename(idea)), "w", encoding="utf-8") as f:
                                f.write(content)
                            idea["_script_final"] = content
                            idea["_step_done_script"] = True
                            self._save_idea_data(idea)
                            self._set_step(idea, "script", "done")
                            self._assemble_final_folder(idea)
                            self.log(f"[{title}] Сценарий готов! ({len(content.split()):,} слов)", "done")
                            play_sound("script_done")
                            # Сразу запускаем SEO-описание в том же чате Claude — не ждём
                            # остальные видео. Финальный проход-подчистка ниже добьёт тех,
                            # кому описание не успело сгенериться.
                            if description_prompt and not os.path.exists(os.path.join(job["video_dir"], "description.txt")):
                                job["_desc_polls"] = 0
                                job["state"] = "sending_description"
                            else:
                                job["state"] = "done"
                        continue

                    try:
                        self.driver.switch_to.window(handle)
                        _time.sleep(1)

                        # "Ответ готов" alert — independent of the Download button.
                        # When a generation we saw running stops streaming, Claude is done →
                        # play the "текст готов, жми Download" sound so the user doesn't have
                        # to watch the tabs. The actual file is still picked up from Downloads.
                        if _is_generating(self.driver, "claude"):
                            job["seen_generating"] = True
                            job["idle_streak"] = 0
                        else:
                            job["idle_streak"] += 1
                            if job["seen_generating"] and not job["ready_alerted"] and job["idle_streak"] >= 2:
                                phase = "черновик" if state == "wait_draft" else "финал"
                                self.log(f"[{title}] Ответ готов — жми Download ({phase})", "done")
                                play_sound("claude_done")
                                job["ready_alerted"] = True

                        claude_state = _detect_claude_state(self.driver, job["known_dl_count"])

                        if claude_state != job["last_claude_state"]:
                            if claude_state == "continue":
                                self.log(f"[{title}] Continue — нажми!", "wait")
                                play_sound("claude_continue")
                            elif claude_state == "retry":
                                self.log(f"[{title}] Retry — нажми!", "err")
                                play_sound("claude_retry")
                            elif claude_state == "download":
                                phase = "черновик" if state == "wait_draft" else "финал"
                                self.log(f"[{title}] Download — нажми! ({phase})", "done")
                                play_sound("claude_done")
                                job["dl_snapshot"] = _snapshot_downloads()
                                job["state"] = "wait_download_draft" if state == "wait_draft" else "wait_download_final"
                            job["last_claude_state"] = claude_state
                    except Exception as e:
                        self.log(f"[{title}] poll: {e}")

                # ── Waiting for user to click Download (draft) ──
                elif state == "wait_download_draft":
                    snap = job.get("dl_snapshot", {})
                    current = _snapshot_downloads()
                    idea_title = idea.get("title", "")
                    for fp, mtime in current.items():
                        if fp not in snap or mtime > snap.get(fp, 0):
                            try:
                                if os.path.getsize(fp) < 500: continue
                            except OSError: continue
                            content = _read_file(fp)
                            if not content: continue
                            words = len(content.split())
                            if words < 3500: continue
                            # Match file to idea by filename
                            if not self._match_file_to_idea(fp, idea_title):
                                continue
                            job["draft"] = content
                            # Save draft
                            dp = os.path.join(job["video_dir"], "script_draft.md")
                            with open(dp, "w", encoding="utf-8") as f: f.write(content)
                            self.log(f"[{title}] Черновик: {words:,} слов", "done")
                            play_sound("draft_ready")
                            # Send to GPT for review
                            if review_prompt:
                                job["state"] = "sending_review"
                            else:
                                job["state"] = "done"
                            break

                # ── Send draft to GPT ──
                elif state == "sending_review":
                    try:
                        # Open a NEW GPT tab for this idea (so reviews don't overwrite each other)
                        before = set(self.driver.window_handles)
                        self.driver.execute_script("window.open('about:blank');")
                        _time.sleep(1)
                        after = set(self.driver.window_handles)
                        new_handles = after - before
                        if not new_handles:
                            self.log(f"[{title}] Не удалось открыть GPT вкладку", "err")
                            job["state"] = "error"; continue
                        gpt_handle = new_handles.pop()
                        job["gpt_handle"] = gpt_handle
                        self.driver.switch_to.window(gpt_handle)
                        _safe_navigate(self.driver, "chatgpt", self.log)
                        msg = f"{review_prompt}\n\nСЦЕНАРИЙ ДЛЯ ПРОВЕРКИ:\n{job['draft']}"
                        _type_prompt(self.driver, msg, "chatgpt", self.log)
                        _send_message(self.driver, "chatgpt", self.log)
                        self.log(f"[{title}] Отправлено в GPT на рецензию", "ok")
                        job["state"] = "wait_review"
                    except Exception as e:
                        retries = job.get("_review_retries", 0)
                        if retries < 2:
                            job["_review_retries"] = retries + 1
                            self.log(f"[{title}] Ошибка GPT, ретрай {retries+1}/2 через 5с: {e}", "err")
                            _time.sleep(5)
                            # stay in sending_review — will retry next patrol cycle
                        else:
                            self.log(f"[{title}] Ошибка GPT после 2 ретраев: {e}", "err")
                            job["state"] = "error"

                # ── Wait for GPT review ──
                elif state == "wait_review":
                    # Check if review file already exists on disk (e.g. saved manually)
                    rp_check = os.path.join(job["video_dir"], "script_review.md")
                    if os.path.exists(rp_check):
                        try:
                            with open(rp_check, "r", encoding="utf-8") as f:
                                review_text = f.read()
                            if len(review_text) > 200:
                                job["review"] = review_text
                                self.log(f"[{title}] Рецензия найдена на диске ({len(review_text):,} ch)", "ok")
                                play_sound("review_ready")
                                job["state"] = "sending_fixes"
                                continue
                        except Exception:
                            pass
                    gpt_handle = job.get("gpt_handle")
                    if not gpt_handle: continue
                    try:
                        self.driver.switch_to.window(gpt_handle)
                        _time.sleep(1)
                        from core import RESPONSE_SELECTORS, _is_generating
                        selector = RESPONSE_SELECTORS["chatgpt"]
                        msgs = self.driver.find_elements(By.CSS_SELECTOR, selector)
                        generating = _is_generating(self.driver, "chatgpt")
                        if not msgs:
                            # Debug: log once per ~minute (every 3rd patrol cycle)
                            poll_count = job.get("_review_polls", 0) + 1
                            job["_review_polls"] = poll_count
                            if poll_count % 3 == 1:
                                self.log(f"[{title}] GPT: 0 msgs (selector={selector}), generating={generating}", "wait")
                        elif msgs:
                            text = msgs[-1].text
                            if text and len(text) > 200 and not generating:
                                job["review"] = text
                                rp = os.path.join(job["video_dir"], "script_review.md")
                                with open(rp, "w", encoding="utf-8") as f: f.write(text)
                                self.log(f"[{title}] Рецензия: {len(text):,} ch", "ok")
                                play_sound("review_ready")
                                job["state"] = "sending_fixes"
                            else:
                                poll_count = job.get("_review_polls", 0) + 1
                                job["_review_polls"] = poll_count
                                if poll_count % 3 == 1:
                                    self.log(f"[{title}] GPT: {len(msgs)} msgs, last={len(text) if text else 0} ch, generating={generating}", "wait")
                    except Exception as e:
                        self.log(f"[{title}] poll GPT: {e}")

                # ── Send review back to Claude ──
                elif state == "sending_fixes":
                    handle = job["claude_handle"]
                    if not handle:
                        self.log(f"[{title}] Нет вкладки Claude для отправки правок!", "err")
                        job["state"] = "error"; continue
                    try:
                        self.driver.switch_to.window(handle)
                        _time.sleep(1)
                        # ВАЖНО (2026-07-20): раньше здесь было «не сокращай, при
                        # необходимости дополни». Рецензия почти всегда требует УБРАТЬ
                        # недостоверное — и в паре с требованием добить объём модель
                        # добивала его новыми выдуманными подробностями. Теперь
                        # достоверность приоритетнее объёма, а добор — только глубиной.
                        fixes = f"""Вот рецензия и замечания от редактора по твоему сценарию:\n\n{job['review']}\n\nВнеси все необходимые правки в сценарий и верни ФИНАЛЬНУЮ версию целиком.\n\nВАЖНО:\n1) ДОСТОВЕРНОСТЬ ВАЖНЕЕ ОБЪЁМА. Всё, что рецензия называет недостоверным, выдуманным, неподтверждённым или неверно атрибутированным — убери или переформулируй так, как она предлагает. Не оставляй это ради объёма.\n2) Целевой объём — 4000-4500 слов. Если после правок текст просел, добирай ГЛУБИНОЙ по уже подтверждённым уликам: подробности объекта, разбор документа целиком, последствия, живые сцены, работа с уже названными источниками. КАТЕГОРИЧЕСКИ НЕЛЬЗЯ добирать объём новыми фактами, именами, цифрами, датами, цитатами и источниками, которых не было ни в сценарии, ни в рецензии. Лучше 3800 слов, где каждое утверждение проверяемо, чем 4500 с одной выдуманной подробностью.\n3) Не приписывай исследователям выводов, которых они не делали, и не обрезай цитаты документов так, чтобы смысл менялся на противоположный.\n4) Сохрани формат — между смысловыми блоками/главами должны быть разделители ---"""
                        _type_prompt(self.driver, fixes, "claude", self.log)
                        _send_message(self.driver, "claude", self.log)
                        self.log(f"[{title}] Правки отправлены в Claude", "ok")
                        job["state"] = "wait_final"
                        job["last_claude_state"] = ""
                        # Reset "ответ готов" detection so the final phase gets its own alert
                        job["seen_generating"] = False
                        job["idle_streak"] = 0
                        job["ready_alerted"] = False
                        # Re-count DL buttons so old ones are ignored
                        job["known_dl_count"] = _count_download_buttons(self.driver)
                        # Baseline Downloads so we only pick up the final saved after this send
                        job["send_snapshot"] = _snapshot_downloads()
                    except Exception as e:
                        self.log(f"[{title}] Ошибка: {e}", "err")
                        job["state"] = "error"

                # ── Waiting for user to click Download (final) ──
                elif state == "wait_download_final":
                    snap = job.get("dl_snapshot", {})
                    current = _snapshot_downloads()
                    idea_title = idea.get("title", "")
                    for fp, mtime in current.items():
                        if fp not in snap or mtime > snap.get(fp, 0):
                            try:
                                if os.path.getsize(fp) < 500: continue
                            except OSError: continue
                            content = _read_file(fp)
                            if not content: continue
                            words = len(content.split())
                            if words < 2500: continue
                            # Match file to idea by filename
                            if not self._match_file_to_idea(fp, idea_title):
                                continue
                            # Save final
                            fp_out = os.path.join(job["video_dir"], self._script_filename(idea))
                            with open(fp_out, "w", encoding="utf-8") as f:
                                f.write(content)
                            idea["_script_final"] = content
                            idea["_step_done_script"] = True
                            self._save_idea_data(idea)
                            self._set_step(idea, "script", "done")
                            self._assemble_final_folder(idea)
                            self.log(f"[{title}] Сценарий готов! ({words:,} слов)", "done")
                            play_sound("script_done")
                            # Сразу запускаем SEO-описание в том же чате Claude (см. выше).
                            if description_prompt and not os.path.exists(os.path.join(job["video_dir"], "description.txt")):
                                job["_desc_polls"] = 0
                                job["state"] = "sending_description"
                            else:
                                job["state"] = "done"
                            break

                # ── Отправка запроса SEO-описания (тот же чат Claude, сразу после финала) ──
                elif state == "sending_description":
                    handle = job.get("claude_handle")
                    if not handle:
                        job["state"] = "done"; continue
                    try:
                        self.driver.switch_to.window(handle)
                        _time.sleep(1)
                        _type_prompt(self.driver, build_description_prompt(description_prompt, title), "claude", self.log)
                        _send_message(self.driver, "claude", self.log)
                        self.log(f"[{title}] Запрошено SEO-описание...", "wait")
                        job["_desc_polls"] = 0
                        job["state"] = "wait_description"
                    except Exception as e:
                        self.log(f"[{title}] Не удалось отправить запрос описания: {e}", "err")
                        job["state"] = "done"

                # ── Ожидание SEO-описания (маркеры ===DESC===) ──
                elif state == "wait_description":
                    handle = job.get("claude_handle")
                    if not handle:
                        job["state"] = "done"; continue
                    from core import RESPONSE_SELECTORS
                    job["_desc_polls"] = job.get("_desc_polls", 0) + 1
                    # Таймаут ~45 циклов патруля: если не пришло — уходим в done,
                    # финальный проход-подчистка ниже добьёт, пока вкладка ещё жива.
                    if job["_desc_polls"] > 45:
                        self.log(f"[{title}] Описание долго не приходит — добьём в финале", "err")
                        job["state"] = "done"; continue
                    try:
                        self.driver.switch_to.window(handle)
                        _time.sleep(1)
                        msgs = self.driver.find_elements(By.CSS_SELECTOR, RESPONSE_SELECTORS["claude"])
                        if not msgs:
                            continue
                        raw = msgs[-1].text or ""
                        if ("DESC_START" in raw or "DESC_END" in raw) and not _is_generating(self.driver, "claude"):
                            got = clean_description_text(raw)
                            if got:
                                try:
                                    with open(os.path.join(job["video_dir"], "description.txt"), "w", encoding="utf-8") as f:
                                        f.write(got)
                                    idea["_description_seo"] = got
                                    self._assemble_final_folder(idea)
                                    self.log(f"[{title}] Описание готово ({len(got):,} зн.)", "done")
                                    play_sound("script_done")
                                except OSError as e:
                                    self.log(f"[{title}] Ошибка сохранения описания: {e}", "err")
                                job["state"] = "done"
                    except Exception as e:
                        self.log(f"[{title}] poll описания: {e}")

            # Status report
            active_jobs = {k: v for k, v in jobs.items() if v["state"] not in ("error", "done")}
            if active_jobs:
                e = int(_time.time() - start)
                states = [f"{v['idea'].get('title','')[:20]}={v['state']}" for v in active_jobs.values()]
                self.log(f"[ПАТРУЛЬ {e//60}m{e%60:02d}s] {' | '.join(states)}")
                _time.sleep(PATROL_INTERVAL + random.uniform(-2, 3))

        # ═══════════════════════════════════════════════
        # SEO-ОПИСАНИЕ — перед закрытием вкладок, в ТОМ ЖЕ чате Claude.
        # Claude уже держит в контексте ресёрч + сценарий, поэтому шлём только
        # короткий промпт описания (без перечитывания и лишних токенов).
        # ═══════════════════════════════════════════════
        if description_prompt:
            from core import RESPONSE_SELECTORS
            for job in jobs.values():
                if self._check_stop():
                    break
                idea = job["idea"]
                handle = job.get("claude_handle")
                title = idea.get("title", "")[:40]
                video_dir = job.get("video_dir", "") or self.project_dir
                # только для готовых сценариев, с открытым чатом, и если описания ещё нет
                if not handle or not idea.get("_script_final"):
                    continue
                if os.path.exists(os.path.join(video_dir, "description.txt")):
                    continue
                try:
                    self.driver.switch_to.window(handle)
                    _time.sleep(1)
                    _type_prompt(self.driver, build_description_prompt(description_prompt, title), "claude", self.log)
                    _send_message(self.driver, "claude", self.log)
                    self.log(f"[{title}] Запрошено SEO-описание...", "wait")
                except Exception as e:
                    self.log(f"[{title}] Не удалось отправить запрос описания: {e}", "err")
                    continue
                got = ""
                for _ in range(45):  # ждём ответ ~ до 3 минут
                    if self._check_stop():
                        break
                    _time.sleep(4)
                    try:
                        msgs = self.driver.find_elements(By.CSS_SELECTOR, RESPONSE_SELECTORS["claude"])
                        if not msgs:
                            continue
                        raw = msgs[-1].text or ""
                        if ("DESC_START" in raw or "DESC_END" in raw) and not _is_generating(self.driver, "claude"):
                            got = clean_description_text(raw)
                            if got:
                                break
                    except Exception:
                        continue
                if got:
                    try:
                        with open(os.path.join(video_dir, "description.txt"), "w", encoding="utf-8") as f:
                            f.write(got)
                        idea["_description_seo"] = got
                        self._assemble_final_folder(idea)
                        self.log(f"[{title}] Описание готово ({len(got):,} зн.)", "done")
                        play_sound("script_done")
                    except OSError as e:
                        self.log(f"[{title}] Ошибка сохранения описания: {e}", "err")
                else:
                    self.log(f"[{title}] Описание не пришло (нет маркеров ===DESC===) — пропускаю", "err")

        # ═══════════════════════════════════════════════
        # CLEANUP
        # ═══════════════════════════════════════════════
        for job in jobs.values():
            for hkey in ("claude_handle", "gpt_handle"):
                handle = job.get(hkey)
                if handle and handle not in self.tab_handles.values():
                    try:
                        self.driver.switch_to.window(handle)
                        self.driver.close()
                    except Exception: pass
        try:
            if self.driver.window_handles:
                self.driver.switch_to.window(self.driver.window_handles[0])
        except Exception: pass

        done_count = sum(1 for j in jobs.values() if j["state"] == "done")
        self.log(f"Генерация завершена: {done_count}/{total} сценариев", "done")
        play_sound("pipeline_done")
        self._refresh_projects()

    def _save_idea_card(self, idea):
        """Manual save: sync all editable fields from card widgets and persist."""
        self._sync_idea_from_card(idea)
        self._save_idea_data(idea)
        self.log(f"Сохранено: {idea.get('title','')[:40]}", "ok")

    def _sync_idea_from_card(self, idea):
        """Read current values from idea card widgets into idea dict."""
        # Get selected title from radio
        entries = idea.get("_title_entries", [])
        title_var = idea.get("_title_var")
        if entries and title_var is not None:
            sel_idx = title_var.get()
            chosen = []
            for i, te in enumerate(entries):
                t = te.get().strip()
                if t:
                    if i == sel_idx:
                        idea["title"] = t
                    chosen.append(t)
            idea["_chosen_titles"] = chosen
        # Fallback: single title entry
        te = idea.get("_title_entry")
        if te and not idea.get("title"):
            idea["title"] = te.get("1.0", "end").strip() if hasattr(te, 'get') else ""
        # Thumb text
        tt = idea.get("_thumb_text_entry")
        if tt:
            idea["thumb_text"] = tt.get().strip()
        # Description
        de = idea.get("_desc_entry")
        if de:
            idea["description"] = de.get("1.0", "end").strip()
        # Scene / Objects
        oe = idea.get("_objects_entry")
        if oe:
            text = oe.get("1.0", "end").strip()
            if idea.get("scene"):
                # Scene mode: single block of text
                idea["scene"] = text
                idea["objects"] = [text] if text else []
            else:
                # Objects mode: one per line
                idea["objects"] = [l.strip() for l in text.split("\n") if l.strip()]

    def _start_idea_thumbs_from_card(self, idea):
        """Start thumbnail generation directly from idea card (skip separate titles step)."""
        if not self._ensure_driver(): return
        self._sync_idea_from_card(idea)
        # All 3 title variants for SEO A/B test; first one used for thumbnail generation
        chosen = [t for t in [idea.get("title",""), idea.get("title_alt1",""), idea.get("title_alt2","")] if t]
        if not chosen: chosen = [idea.get("title", "")]
        idea["_chosen_titles"] = chosen
        idea["_step_done_titles"] = True
        self._save_idea_data(idea)
        threading.Thread(target=self._run_step_thumbs, args=(idea, chosen), daemon=True).start()

    def _start_idea_titles(self,idea):
        """User clicked 'Generate titles' inside an idea tab."""
        if not self._ensure_driver(): return
        # Update idea title/desc from textboxes if edited
        te=idea.get("_title_entry");de=idea.get("_desc_entry");oe=idea.get("_objects_entry")
        if te: idea["title"]=te.get("1.0","end").strip()
        if de: idea["description"]=de.get("1.0","end").strip()
        if oe: idea["objects"]=[l.strip() for l in oe.get("1.0","end").strip().split("\n") if l.strip()]
        threading.Thread(target=self._run_step_titles,args=(idea,),daemon=True).start()

    def _run_step_titles(self,idea):
        self._set_step(idea,"titles","active")
        titles=self._do_titles(idea)
        if self._check_stop(): return
        if not titles:
            self._set_step(idea,"titles","error");return
        idea["_title_variants"]=titles
        idea["_step_done_titles"]=True
        self._save_idea_data(idea)
        self._set_step(idea,"titles","done")
        self.after(0, lambda: self._show_titles_in_tab(idea,titles))

    def _start_idea_thumbs(self,idea):
        """User clicked 'Generate thumbnails' after selecting titles."""
        if not self._ensure_driver(): return
        chosen=idea.get("_chosen_titles",[])
        if not chosen: self.log("Сначала выбери названия","err");return
        # Sync objects from textbox
        oe=idea.get("_objects_entry")
        if oe: idea["objects"]=[l.strip() for l in oe.get("1.0","end").strip().split("\n") if l.strip()]
        threading.Thread(target=self._run_step_thumbs,args=(idea,chosen),daemon=True).start()

    def _run_step_thumbs(self,idea,chosen):
        self._set_step(idea,"thumbs","active")
        gen=self._do_thumbnails(idea,chosen)
        if self._check_stop(): return
        if not gen:
            self._set_step(idea,"thumbs","error");return
        idea["_generated_thumbs"]=gen
        idea["_step_done_thumbs"]=True
        self._save_idea_data(idea)
        self._set_step(idea,"thumbs","done")
        self.after(0, lambda: self._show_thumbs_in_tab(idea,gen))

    def _start_idea_research(self,idea):
        """User clicked 'Start research' after confirming thumbnails."""
        if not self._ensure_driver(): return
        threading.Thread(target=self._run_step_research,args=(idea,),daemon=True).start()

    def _run_step_research(self,idea):
        self._set_step(idea,"research","active")

        # Prepare prompt and show input UI
        idea["_research_done_event"] = threading.Event()
        self._do_research(idea)

        # Wait for user to paste results and click ЕХАЛА
        self.log("Ждём результат исследования от пользователя...", "wait")
        idea["_research_done_event"].wait()

        if self._check_stop():
            return

        # Manual paste — no validation, just accept what user gave
        research_text = idea.get("_research_text", "")
        if not research_text or len(research_text) < 100:
            self.log("Ресёрч не удался — текст слишком короткий!", "err")
            self._set_step(idea,"research","error")
            return

        words = len(research_text.split())
        self.log(f"Ресёрч принят: {words:,} слов", "ok")
        idea["_step_done_research"]=True
        self._save_idea_data(idea)
        self._set_step(idea,"research","done")

    def _start_idea_script(self,idea):
        if not self._ensure_driver(): return
        threading.Thread(target=self._run_step_script,args=(idea,),daemon=True).start()

    def _run_step_script(self,idea):
        self._set_step(idea,"script","active")
        try:
            from scriptwriter import run_script_pipeline

            # Load research text for THIS specific idea
            research_text = idea.get("_research_text", "")
            if not research_text:
                # Find this idea's video folder by index
                idx = idea.get("_idx", 0)
                prefix = f"video_{idx+1}_"
                for d in os.listdir(self.project_dir):
                    if d.startswith(prefix) and os.path.isdir(os.path.join(self.project_dir, d)):
                        rp = os.path.join(self.project_dir, d, "research.md")
                        if os.path.exists(rp):
                            with open(rp, "r", encoding="utf-8") as f:
                                research_text = f.read()
                            idea["_research_text"] = research_text
                            break

            if not research_text:
                self.log("Нет текста исследования — сначала запусти ресёрч", "err")
                self._set_step(idea, "script", "error")
                return

            video_dir = idea.get("_video_dir", "") or self.project_dir
            result = run_script_pipeline(
                self.driver, idea, research_text,
                self.tab_handles, video_dir,
                log=self.log, stop_check=self._check_stop, language=self.project_language
            )

            if result and result.get("final"):
                idea["_step_done_script"] = True
                idea["_script_final"] = result.get("final", "")
                self._save_idea_data(idea)
                # Report + validation
                from stats import format_report_script, validate_script
                script_ok = format_report_script(
                    result.get("draft",""), result.get("review",""), result.get("final",""),
                    log=self.log
                )
                if not script_ok:
                    self.log("Сценарий не прошёл валидацию — СТОП. Проверь и перезапусти через ↻", "err")
                    self._set_step(idea, "script", "error")
                    return
                self._set_step(idea, "script", "done")
                # Assemble final delivery folder
                self._assemble_final_folder(idea)
            else:
                self._set_step(idea, "script", "error")

        except Exception as e:
            self.log(f"Ошибка: {e}", "err")
            self._set_step(idea, "script", "error")
        self._refresh_projects()

    @staticmethod
    def _script_filename(idea):
        """Build script filename from idea title: '{title}.txt'"""
        title = idea.get("title", "script_final")
        safe = "".join(c for c in title if c.isalnum() or c in " _-")[:70].strip()
        return f"{safe or 'script_final'}.txt"

    def _assemble_final_folder(self, idea):
        """Create a delivery folder named after the video title with all assets."""
        title = idea.get("title", "Untitled")
        safe_title = "".join(c for c in title if c.isalnum() or c in " _-")[:80].strip()
        final_dir = os.path.join(self.project_dir, safe_title)
        os.makedirs(final_dir, exist_ok=True)

        copied = []
        video_dir = idea.get("_video_dir", "")

        # Collect ALL video_N_ folders for this idea (files may be split across them)
        idea_idx = idea.get("_idx", 0)
        prefix = f"video_{idea_idx+1}_"
        all_video_dirs = []
        if video_dir and os.path.isdir(video_dir):
            all_video_dirs.append(video_dir)
        try:
            for d in os.listdir(self.project_dir):
                dp = os.path.join(self.project_dir, d)
                try:
                    if d.startswith(prefix) and os.path.isdir(dp) and dp not in all_video_dirs:
                        all_video_dirs.append(dp)
                except OSError:
                    pass
        except Exception as e:
            self.log(f"  listdir ошибка: {e}")
        search_dirs = all_video_dirs + [self.project_dir]
        self.log(f"  Сборка: idx={idea_idx}, video_dirs={len(all_video_dirs)}, final_dir={os.path.basename(final_dir)}")
        for vd in all_video_dirs:
            self.log(f"    -> {os.path.basename(vd)}")

        # 1. Copy previews from idea's video_dir (where _on_thumbs_done saved them)
        for label in ["PreviewA", "PreviewB", "PreviewC"]:
            found = False
            for search_dir in search_dirs:
                if not search_dir or not os.path.isdir(search_dir):
                    continue
                for ext in [".jpg", ".png", ".webp"]:
                    src = os.path.join(search_dir, f"{label}{ext}")
                    try:
                        if os.path.exists(src):
                            dst = os.path.join(final_dir, f"{label}{ext}")
                            shutil.copy2(src, dst)
                            copied.append(label)
                            found = True
                            break
                    except OSError:
                        pass
                if found:
                    break
            # Fallback: use chosen_thumbs image_path / final_path
            if not found:
                chosen_thumbs = idea.get("_chosen_thumbs", [])
                idx = ["PreviewA", "PreviewB", "PreviewC"].index(label)
                if idx < len(chosen_thumbs):
                    for key in ("final_path", "image_path"):
                        src = chosen_thumbs[idx].get(key, "")
                        try:
                            if src and os.path.exists(src):
                                ext = os.path.splitext(src)[1] or ".jpg"
                                dst = os.path.join(final_dir, f"{label}{ext}")
                                shutil.copy2(src, dst)
                                copied.append(label)
                                break
                        except OSError:
                            pass

        # 2. Copy research
        research_path = idea.get("_research_path", "")
        try:
            if research_path and os.path.exists(research_path):
                shutil.copy2(research_path, os.path.join(final_dir, "research.md"))
                copied.append("research")
            else:
                for sd in search_dirs:
                    if not os.path.isdir(sd): continue
                    rp = os.path.join(sd, "research.md")
                    if os.path.exists(rp):
                        shutil.copy2(rp, os.path.join(final_dir, "research.md"))
                        copied.append("research")
                        break
        except OSError as e:
            self.log(f"  Research copy error: {e}")

        # 3. Copy final script as {title}.txt
        script_fname = self._script_filename(idea)
        final_script = idea.get("_script_final", "")
        try:
            if final_script:
                with open(os.path.join(final_dir, script_fname), "w", encoding="utf-8") as f:
                    f.write(final_script)
                copied.append("script")
            else:
                # Try to find script file in all video dirs
                for search_dir in search_dirs:
                    if not search_dir or not os.path.isdir(search_dir): continue
                    for try_name in [script_fname, "script_final.md"]:
                        sp = os.path.join(search_dir, try_name)
                        if os.path.exists(sp):
                            shutil.copy2(sp, os.path.join(final_dir, script_fname))
                            copied.append("script")
                            break
                    if "script" in copied: break
        except OSError as e:
            self.log(f"  Script copy error: {e}")

        # 3.5. Copy SEO description (живой текст + источники)
        try:
            desc_text = idea.get("_description_seo", "")
            if desc_text:
                with open(os.path.join(final_dir, "description.txt"), "w", encoding="utf-8") as f:
                    f.write(desc_text)
                copied.append("description")
            else:
                for search_dir in search_dirs:
                    if not search_dir or not os.path.isdir(search_dir): continue
                    dp = os.path.join(search_dir, "description.txt")
                    if os.path.exists(dp):
                        shutil.copy2(dp, os.path.join(final_dir, "description.txt"))
                        copied.append("description")
                        break
        except OSError as e:
            self.log(f"  Description copy error: {e}")

        self.log(f"  Скопировано: {copied if copied else 'НИЧЕГО!'}", "info" if copied else "err")

        # 4. Create SEO file with title variants for A/B test
        titles = idea.get("_chosen_titles", [])
        if not titles:
            titles = [idea.get("title", "")]
            alt1 = idea.get("title_alt1", "")
            alt2 = idea.get("title_alt2", "")
            if alt1: titles.append(alt1)
            if alt2: titles.append(alt2)

        seo_lines = [
            f"# SEO — A/B Test Titles",
            f"",
            f"Video: {title}",
            f"",
        ]
        labels_ab = ["A (основное)", "B (альтернатива)", "C (альтернатива)"]
        for i, t in enumerate(titles[:3]):
            seo_lines.append(f"Title {labels_ab[i]}: {t}")

        thumb_text = idea.get("thumb_text", "")
        if thumb_text:
            seo_lines.append(f"")
            seo_lines.append(f"Thumbnail text: {thumb_text}")

        title_ru = idea.get("title_ru", "")
        if title_ru:
            seo_lines.append(f"")
            seo_lines.append(f"Title (RU): {title_ru}")

        # Предохранитель: предупреждаем, если какое-то название длиннее 100 символов
        for _t in (list(titles[:3]) + ([title_ru] if title_ru else [])):
            if _t and len(_t) > 100:
                self.log(f"⚠ Название {len(_t)} симв (>100) — стоит сократить: {_t[:55]}…", "err")

        with open(os.path.join(final_dir, "SEO.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(seo_lines))
        copied.append("SEO")

        self.log(f"Папка готова: {safe_title}/ ({', '.join(copied)})", "done")

    def _attach_tab_to_idea(self, idea):
        """Attach the CURRENT browser tab to an idea for script monitoring.
        User opens Claude manually, starts working, then clicks this button
        to let the software monitor that tab for downloads."""
        if not self._ensure_driver(): return
        title = idea.get("title", "")[:40]

        # Get current active tab handle
        try:
            current_handle = self.driver.current_window_handle
        except Exception as e:
            self.log(f"Нет активной вкладки: {e}", "err")
            return

        idea["_attached_claude_handle"] = current_handle
        self.log(f"Вкладка привязана к идее: {title}", "ok")
        self.log(f"Софт будет мониторить эту вкладку для скачивания черновика/финала", "info")

        # Start monitoring thread
        threading.Thread(
            target=self._monitor_attached_tab, args=(idea,), daemon=True
        ).start()

    def _monitor_attached_tab(self, idea):
        """Monitor an attached tab for script downloads."""
        from scriptwriter import _snapshot_downloads, _read_file, _detect_claude_state, _count_download_buttons
        import time as _time

        title = idea.get("title", "")[:30]
        handle = idea.get("_attached_claude_handle")
        if not handle:
            return

        self._set_step(idea, "script", "active")
        video_dir = idea.get("_video_dir", "") or self.project_dir

        # Initial state
        dl_snapshot = _snapshot_downloads()
        state = "wait_draft"  # or wait_final if draft exists
        draft_path = os.path.join(video_dir, "script_draft.md")
        if os.path.exists(draft_path) and os.path.getsize(draft_path) > 500:
            state = "wait_final"
            self.log(f"[{title}] Черновик уже есть, жду финал...", "info")
        else:
            self.log(f"[{title}] Жду черновик...", "info")

        while not self._check_stop():
            _time.sleep(15)

            # Check for new downloads matching this idea
            current = _snapshot_downloads()
            idea_title = idea.get("title", "")
            for fp, mtime in current.items():
                if fp not in dl_snapshot or mtime > dl_snapshot.get(fp, 0):
                    try:
                        if os.path.getsize(fp) < 500: continue
                    except OSError: continue
                    content = _read_file(fp)
                    if not content: continue
                    words = len(content.split())
                    if words < 3500: continue
                    if not self._match_file_to_idea(fp, idea_title): continue

                    if state == "wait_draft":
                        dp = os.path.join(video_dir, "script_draft.md")
                        with open(dp, "w", encoding="utf-8") as f: f.write(content)
                        idea["_script_draft"] = content
                        self.log(f"[{title}] Черновик: {words:,} слов. Теперь жду финал...", "done")
                        from sounds import play_sound
                        play_sound("draft_ready")
                        state = "wait_final"
                        dl_snapshot = _snapshot_downloads()  # reset snapshot
                        break

                    elif state == "wait_final":
                        fp_out = os.path.join(video_dir, self._script_filename(idea))
                        with open(fp_out, "w", encoding="utf-8") as f:
                            f.write(content)
                        idea["_script_final"] = content
                        idea["_step_done_script"] = True
                        self._save_idea_data(idea)
                        self._set_step(idea, "script", "done")
                        self._assemble_final_folder(idea)
                        self.log(f"[{title}] Сценарий готов! ({words:,} слов)", "done")
                        from sounds import play_sound
                        play_sound("script_done")
                        return  # done monitoring

            # Also peek at Claude tab state for notifications
            try:
                self.driver.switch_to.window(handle)
                _time.sleep(0.5)
                known_dl = _count_download_buttons(self.driver)
                claude_state = _detect_claude_state(self.driver, 0)
                if claude_state == "download":
                    phase = "черновик" if state == "wait_draft" else "финал"
                    self.log(f"[{title}] Download готов — нажми! ({phase})", "done")
                    from sounds import play_sound
                    play_sound("claude_done")
                    dl_snapshot = _snapshot_downloads()
                elif claude_state == "continue":
                    from sounds import play_sound
                    play_sound("claude_continue")
                elif claude_state == "retry":
                    from sounds import play_sound
                    play_sound("claude_retry")
            except Exception:
                pass  # tab might be closed or driver busy

        self._set_step(idea, "script", "error")

    def _redo_step(self,idea,step_key):
        """Re-run a specific step for an idea."""
        if step_key=="thumbs":
            self._start_idea_thumbs_from_card(idea)
        elif step_key=="research":
            self._start_idea_research(idea)
        elif step_key=="script":
            self._start_idea_script(idea)

    # ── Pipeline steps ──
    def _do_titles(self,idea):
        try:
            from core import run_title_pipeline
            st=load_state(self.project_dir) or {}
            return run_title_pipeline(self.driver,idea,st.get("analyses",{}),
                self.tab_handles,self.project_dir,log=self.log,stop_check=self._check_stop,language=self.project_language)
        except Exception as e:
            self.log(f"Ошибка: {e}","err");return []

    def _do_thumbnails(self,idea,titles):
        try:
            from core import run_thumbnail_pipeline_multi
            return run_thumbnail_pipeline_multi(self.driver,idea,titles,
                self.my_popular_path,self.tab_handles,self.project_dir,log=self.log,stop_check=self._check_stop,language=self.project_language)
        except Exception as e:
            self.log(f"Ошибка: {e}","err");return None


    def _do_research(self, idea):
        """Semi-auto research: prepare prompt, copy to clipboard, user does Deep Research, pastes result back."""
        try:
            from research import RESEARCH_PROMPT
            from stats import format_report_research
            import shutil, subprocess
            from datetime import datetime

            idea_title = idea.get("title", "")
            idea_desc = idea.get("description", "")
            idea_idx = idea.get("_idx", 0)
            chosen_titles = idea.get("_chosen_titles", [])
            chosen_thumbs = idea.get("_chosen_thumbs", [])
            titles_list = "\n".join(f"- {t}" for t in chosen_titles)

            # Create video folder
            safe_name = "".join(c for c in idea_title if c.isalnum() or c in " _-")[:50].strip()
            video_dir = os.path.join(self.project_dir, f"video_{idea_idx+1}_{safe_name}")
            os.makedirs(video_dir, exist_ok=True)

            # Copy thumbnails
            for i, thumb in enumerate(chosen_thumbs):
                src = thumb.get("image_path", thumb.get("final_path", ""))
                if src and os.path.exists(src):
                    safe_t = "".join(c for c in thumb.get("title", f"v{i}")
                                     if c.isalnum() or c in " _-")[:40].strip()
                    dst = os.path.join(video_dir, f"thumbnail_{i+1}_{safe_t}.jpg")
                    shutil.copy2(src, dst)

            # Save titles
            with open(os.path.join(video_dir, "titles.txt"), "w", encoding="utf-8") as f:
                for t in chosen_titles:
                    f.write(f"{t}\n")

            # Build research prompt
            prompt = RESEARCH_PROMPT.replace("{idea_title}", idea_title)

            # Copy prompt to clipboard (native Tkinter — safe from injection)
            try:
                self.clipboard_clear()
                self.clipboard_append(prompt)
            except Exception:
                pass

            # Save prompt to file too
            prompt_path = os.path.join(video_dir, "research_prompt.txt")
            with open(prompt_path, "w", encoding="utf-8") as f:
                f.write(prompt)

            self.log(f"Промпт для ресёрча готов ({len(prompt)} ch)", "ok")
            self.log(f"Скопирован в буфер обмена + сохранен: {prompt_path}", "info")

            # Store for later
            idea["_video_dir"] = video_dir
            idea["_research_prompt"] = prompt
            self._save_idea_data(idea)

            # Show research input UI in the idea tab
            self.after(0, lambda: self._show_research_input(idea))

        except Exception as e:
            self.log(f"Ошибка: {e}", "err")
            import traceback; self.log(traceback.format_exc())

    def _show_research_input(self, idea):
        """Show UI for pasting research results."""
        content = idea.get("_content")
        if not content:
            return

        for w in content.winfo_children():
            w.destroy()

        # Instructions
        ctk.CTkLabel(content, text="DEEP RESEARCH",
                     font=ctk.CTkFont(size=18, weight="bold"), text_color=G
                     ).pack(anchor="w", padx=8, pady=(8, 4))

        ctk.CTkLabel(content,
                     text="1. Промпт скопирован в буфер обмена\n"
                          "2. Открой AI (ChatGPT/Claude) для Deep Research\n"
                          "3. Вставь промпт (Ctrl+V) и отправь\n"
                          "4. Дождись плана и нажми 'Start research'\n"
                          "5. Когда готово: Share and export > Copy contents\n"
                          "6. Вставь результат ниже и нажми СОХРАНИТЬ РЕСЁРЧ",
                     font=ctk.CTkFont(size=12), text_color=T,
                     justify="left", anchor="w"
                     ).pack(anchor="w", padx=8, pady=(0, 8))

        # Button to re-copy prompt
        ctk.CTkButton(content, text="Скопировать промпт заново", height=30,
                      fg_color=A, hover_color=AH, font=ctk.CTkFont(size=11),
                      command=lambda: self._copy_research_prompt(idea)
                      ).pack(anchor="w", padx=8, pady=(0, 8))

        # Text area for pasting research results
        ctk.CTkLabel(content, text="Вставь результат исследования:",
                     font=ctk.CTkFont(size=12, weight="bold"), text_color=T
                     ).pack(anchor="w", padx=8, pady=(4, 2))

        text_box = ctk.CTkTextbox(content, height=300, fg_color=BI, text_color=T,
                                  font=ctk.CTkFont(size=11), corner_radius=6)
        text_box.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        idea["_research_textbox"] = text_box

        # Save research button
        ctk.CTkButton(content, text="СОХРАНИТЬ РЕСЁРЧ", height=44,
                      fg_color=G, hover_color="#7c3aed", text_color="#15101f",
                      font=ctk.CTkFont(size=16, weight="bold"),
                      command=lambda: self._on_research_submitted(idea)
                      ).pack(fill="x", padx=8, pady=(0, 8))

        # Switch to this tab
        idx = idea.get("_idx", 0)
        self.tv.set(f"Идея {idx+1}")

    def _copy_research_prompt(self, idea):
        """Re-copy research prompt to clipboard. Rebuilds prompt if not cached."""
        prompt = idea.get("_research_prompt", "")
        if not prompt:
            # Rebuild prompt from idea data (cached version lost after restart)
            try:
                from research import RESEARCH_PROMPT
                prompt = RESEARCH_PROMPT.replace("{idea_title}", idea.get("title", ""))
                idea["_research_prompt"] = prompt
            except Exception as e:
                self.log(f"Не удалось собрать промпт: {e}", "err")
                return
        try:
            self.clipboard_clear()
            self.clipboard_append(prompt)
            self.log(f"Промпт скопирован ({len(prompt)} символов)", "ok")
        except Exception:
            self.log("Не удалось скопировать", "err")

    def _on_research_submitted(self, idea):
        """User pasted research and clicked ЕХАЛА."""
        from stats import format_report_research
        from datetime import datetime

        text_box = idea.get("_research_textbox")
        if not text_box:
            return

        research_text = text_box.get("1.0", "end").strip()
        if not research_text or len(research_text) < 200:
            self.log(f"Текст слишком короткий ({len(research_text)} ch). Вставь результат!", "err")
            return

        video_dir = idea.get("_video_dir", "")
        idea_title = idea.get("title", "")

        if not video_dir:
            idx = idea.get("_idx", 0)
            safe = "".join(c for c in idea_title if c.isalnum() or c in " _-")[:50].strip()
            video_dir = os.path.join(self.project_dir, f"video_{idx+1}_{safe}")
            os.makedirs(video_dir, exist_ok=True)
            idea["_video_dir"] = video_dir

        # Save research
        research_path = os.path.join(video_dir, "research.md")
        with open(research_path, "w", encoding="utf-8") as f:
            f.write(f"# Исследование: {idea_title}\n\n")
            f.write(f"**Дата:** {datetime.now():%Y-%m-%d %H:%M}\n")
            f.write(f"**Источник:** Deep Research\n\n---\n\n")
            f.write(research_text)

        idea["_research_text"] = research_text
        idea["_research_path"] = research_path
        self._save_idea_data(idea)

        self.log(f"Ресёрч сохранен: {len(research_text)} символов", "ok")

        # Report + validation
        ok, report = format_report_research(research_text, log=self.log)

        # Mark step done
        idea["_step_done_research"] = True
        self._set_step(idea, "research", "done")

        # Signal that research step is complete (unblock _run_step_research if thread is waiting)
        ev = idea.get("_research_done_event")
        if ev:
            ev.set()

    # ── Show titles in idea tab ──
    def _show_titles_in_tab(self,idea,titles):
        def _do():
            content=idea["_content"]
            # Clear
            for w in content.winfo_children(): w.destroy()

            ctk.CTkLabel(content,text="Названия — выбери 1-3 + редактируй",
                font=ctk.CTkFont(size=14,weight="bold"),text_color=T).pack(anchor="w",padx=4,pady=(4,4))

            idea["_title_rows"]=[]
            for t in titles:
                cd=ctk.CTkFrame(content,fg_color=BC,corner_radius=8,border_width=1,border_color=A)
                cd.pack(fill="x",pady=2)
                rw=ctk.CTkFrame(cd,fg_color="transparent");rw.pack(fill="x",padx=8,pady=5)
                v=ctk.BooleanVar()
                ctk.CTkCheckBox(rw,text="",variable=v,width=22,fg_color=G).pack(side="left",padx=(0,6))
                te=ctk.CTkEntry(rw,height=28,fg_color=BI,border_color="#40315f",
                    font=ctk.CTkFont(size=12,weight="bold"),text_color=T)
                te.pack(side="left",fill="x",expand=True,padx=(0,6))
                te.insert(0,t.get("title",""))
                ctk.CTkLabel(rw,text=f'{t.get("source","").upper()}',font=ctk.CTkFont(size=9),text_color=TD).pack(side="right")
                idea["_title_rows"].append((v,te))

            ctk.CTkButton(content,text="ДАЛЕЕ — генерация превью",height=34,fg_color=G,hover_color="#7c3aed",
                text_color="#15101f",font=ctk.CTkFont(size=12,weight="bold"),
                command=lambda:self._on_titles_done(idea)).pack(fill="x",padx=4,pady=(6,4))

            # Switch to this tab
            idx=idea.get("_idx",0)
            self.tv.set(f"Идея {idx+1}")
        self.after(0,_do)

    def _on_titles_done(self,idea):
        chosen=[te.get().strip() for v,te in idea.get("_title_rows",[]) if v.get() and te.get().strip()]
        if not chosen: self.log("Выбери хотя бы 1!","err");return
        if len(chosen)>3: self.log("Максимум 3!","err");return
        idea["_chosen_titles"]=chosen
        self._save_idea_data(idea)
        # Report
        from stats import format_report_titles
        format_report_titles(chosen, log=self.log)
        # Start thumbnails
        self._start_idea_thumbs(idea)

    # ── Show thumbnails in idea tab ──
    def _show_thumbs_in_tab(self,idea,generated):
        def _do():
            content=idea["_content"]
            for w in content.winfo_children(): w.destroy()

            if not generated:
                ctk.CTkLabel(content,text="Не удалось сгенерировать превью",
                    font=ctk.CTkFont(size=12),text_color=E).pack(padx=4,pady=10)
                return

            # Filter out entries with no prompts
            valid = [g for g in generated if g.get("prompts")]
            total_imgs = sum(sum(len(p.get("images",[])) for p in g.get("prompts",[])) for g in valid)
            ctk.CTkLabel(content,text=f"Превью — выбери лучшее ({total_imgs} вариантов)",
                font=ctk.CTkFont(size=14,weight="bold"),text_color=T).pack(anchor="w",padx=4,pady=(4,4))

            idea["_thumb_sels"]=[]
            for ti,entry in enumerate(valid):
                self._make_thumb_group(content,idea,entry,ti,valid)

            ctk.CTkButton(content,text="ПОДТВЕРДИТЬ ПРЕВЬЮ",height=34,fg_color=S,hover_color="#12b886",
                text_color="#15101f",font=ctk.CTkFont(size=12,weight="bold"),
                command=lambda:self._on_thumbs_done(idea,valid)).pack(fill="x",padx=4,pady=(6,4))

            idx=idea.get("_idx",0)
            self.tv.set(f"Идея {idx+1}")
        self.after(0,_do)

    def _open_thumb_fullscreen(self, image_path):
        """Open a thumbnail in a large popup window."""
        if not image_path or not os.path.exists(image_path):
            return
        win = ctk.CTkToplevel(self)
        win.title("Превью")
        win.configure(fg_color="#0e0b16")
        win.attributes("-topmost", True)
        try:
            pil = PILImage.open(image_path)
            # Scale to fit ~900px wide
            w, h = pil.size
            max_w = min(1200, self.winfo_screenwidth() - 100)
            max_h = min(750, self.winfo_screenheight() - 150)
            ratio = min(max_w / w, max_h / h)
            new_size = (int(w * ratio), int(h * ratio))
            pil_resized = pil.resize(new_size, PILImage.LANCZOS)
            ci = ctk.CTkImage(light_image=pil_resized, dark_image=pil_resized, size=new_size)
            lb = ctk.CTkLabel(win, image=ci, text="")
            lb.pack(padx=10, pady=10)
            lb._ci = ci  # prevent GC
            win.geometry(f"{new_size[0]+20}x{new_size[1]+20}")
        except Exception as e:
            ctk.CTkLabel(win, text=f"Ошибка: {e}", text_color=E).pack(padx=20, pady=20)

    def _make_thumb_group(self, parent, idea, entry, ti, generated=None):
        title = entry.get("title", "")
        prompts = entry.get("prompts", [])

        card = ctk.CTkFrame(parent, fg_color=BC, corner_radius=10, border_width=2, border_color=G)
        card.pack(fill="x", pady=6)

        # Header
        hdr = ctk.CTkFrame(card, fg_color="transparent")
        hdr.pack(fill="x", padx=10, pady=(8, 4))
        ctk.CTkLabel(hdr, text=title, font=ctk.CTkFont(size=12, weight="bold"),
            text_color=T, wraplength=600, anchor="w").pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(hdr, text="выбери 1-3 превью",
            font=ctk.CTkFont(size=9), text_color=TD).pack(side="right")

        # Flatten all images
        flat = []
        cb_vars = []
        for pi, pd in enumerate(prompts):
            imgs = pd.get("images", [])
            if not imgs and pd.get("image_path"):
                imgs = [{"variant": 0, "image_path": pd["image_path"]}]
            for img in imgs:
                flat.append((len(flat), pd, img))

        # Grid: 2 columns
        grid = ctk.CTkFrame(card, fg_color="transparent")
        grid.pack(fill="x", padx=8, pady=(0, 8))
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)

        for gi, (idx, pd, img) in enumerate(flat):
            row = gi // 2
            col = gi % 2

            vf = ctk.CTkFrame(grid, fg_color="#1a1330", corner_radius=8,
                border_width=2, border_color="#1f1834")
            vf.grid(row=row, column=col, sticky="nsew", padx=4, pady=4)

            # Info row: checkbox + source label + regen button
            info = ctk.CTkFrame(vf, fg_color="transparent")
            info.pack(fill="x", padx=6, pady=(6, 2))
            src = pd.get("source", "")
            vi = img.get("variant", 0)
            cb_var = ctk.BooleanVar(value=False)
            cb_vars.append(cb_var)
            ctk.CTkCheckBox(info, text=f"{src[:6].upper()} v{vi+1}",
                variable=cb_var, width=22,
                font=ctk.CTkFont(size=10, weight="bold"),
                fg_color=S, hover_color="#12b886",
                command=lambda vf_=vf, cbv=cb_var:
                    vf_.configure(border_color=S if cbv.get() else "#1f1834",
                                  border_width=3 if cbv.get() else 2)).pack(side="left")
            ctk.CTkButton(info, text="Перегенерировать", width=110, height=22,
                fg_color="#fb7185", hover_color="#e11d48",
                font=ctk.CTkFont(size=9),
                command=lambda _pd=pd, _img=img, _idea=idea, _entry=entry, _parent=parent, _generated=generated:
                    self._open_regen_dialog(_pd, _img, _idea, _entry, _parent, _generated)).pack(side="right")

            # Image preview — click to zoom
            ip = img.get("image_path", "")
            if ip and os.path.exists(ip):
                try:
                    pil = PILImage.open(ip)
                    pil_thumb = pil.copy()
                    pil_thumb.thumbnail((380, 220))
                    ci = ctk.CTkImage(light_image=pil_thumb, dark_image=pil_thumb, size=pil_thumb.size)
                    lb = ctk.CTkLabel(vf, image=ci, text="", cursor="hand2")
                    lb.pack(padx=6, pady=(2, 4))
                    lb._ci = ci
                    lb.bind("<Button-1>", lambda e, p=ip: self._open_thumb_fullscreen(p))
                    ctk.CTkLabel(vf, text="кликни для увеличения",
                        font=ctk.CTkFont(size=8), text_color="#3d3560").pack(pady=(0, 4))
                except Exception:
                    ctk.CTkLabel(vf, text="ошибка загрузки", text_color=E,
                        font=ctk.CTkFont(size=9)).pack(pady=10)
            else:
                ctk.CTkLabel(vf, text="нет изображения", text_color=TD,
                    font=ctk.CTkFont(size=10)).pack(pady=20)

        idea.setdefault("_thumb_sels", []).append((cb_vars, entry, flat))

    def _show_chosen_thumbs(self, idea):
        """Show already-chosen previews (after restart) — read-only display."""
        content = idea.get("_content")
        if not content: return
        for w in content.winfo_children(): w.destroy()

        chosen = idea.get("_chosen_thumbs", [])
        ctk.CTkLabel(content, text=f"Выбранные превью ({len(chosen)})",
            font=ctk.CTkFont(size=14, weight="bold"), text_color=T).pack(anchor="w", padx=8, pady=(8, 4))

        labels = ["PreviewA", "PreviewB", "PreviewC"]
        grid = ctk.CTkFrame(content, fg_color="transparent")
        grid.pack(fill="x", padx=8, pady=4)
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)
        grid.columnconfigure(2, weight=1)

        for i, c in enumerate(chosen):
            vf = ctk.CTkFrame(grid, fg_color="#1a1330", corner_radius=8,
                border_width=2, border_color=S)
            vf.grid(row=0, column=i, sticky="nsew", padx=4, pady=4)

            ctk.CTkLabel(vf, text=labels[i], font=ctk.CTkFont(size=11, weight="bold"),
                text_color=S).pack(padx=6, pady=(6, 2))

            # Try PreviewX file — first in video_dir, then project_dir
            shown = False
            idea_vdir = idea.get("_video_dir", "")
            for search_dir in [idea_vdir, self.project_dir]:
                if not search_dir or shown:
                    break
                for ext in [".jpg", ".png", ".webp"]:
                    fp = os.path.join(search_dir, f"{labels[i]}{ext}")
                    if os.path.exists(fp):
                        try:
                            pil = PILImage.open(fp)
                            pil.thumbnail((300, 180))
                            ci = ctk.CTkImage(light_image=pil, dark_image=pil, size=pil.size)
                            lb = ctk.CTkLabel(vf, image=ci, text="", cursor="hand2")
                            lb.pack(padx=6, pady=(2, 6))
                            lb._ci = ci
                            lb.bind("<Button-1>", lambda e, p=fp: self._open_thumb_fullscreen(p))
                            shown = True
                        except Exception:
                            pass
                        break
            if not shown:
                ip = c.get("image_path", "") or c.get("final_path", "")
                if ip and os.path.exists(ip):
                    try:
                        pil = PILImage.open(ip)
                        pil.thumbnail((300, 180))
                        ci = ctk.CTkImage(light_image=pil, dark_image=pil, size=pil.size)
                        lb = ctk.CTkLabel(vf, image=ci, text="", cursor="hand2")
                        lb.pack(padx=6, pady=(2, 6))
                        lb._ci = ci
                        lb.bind("<Button-1>", lambda e, p=ip: self._open_thumb_fullscreen(p))
                        shown = True
                    except Exception:
                        pass
            if not shown:
                ctk.CTkLabel(vf, text="файл удалён", text_color=TD,
                    font=ctk.CTkFont(size=10)).pack(pady=20)

            src = c.get("source", "")
            if src:
                ctk.CTkLabel(vf, text=src.upper(), font=ctk.CTkFont(size=9),
                    text_color=TD).pack(pady=(0, 4))

    def _open_regen_dialog(self, pd, img, idea, entry, parent, generated):
        """Open dialog to enter feedback and regenerate a thumbnail."""
        win = ctk.CTkToplevel(self)
        win.title("Перегенерация превью")
        win.configure(fg_color=BD)
        win.attributes("-topmost", True)
        win.geometry("560x400")

        ctk.CTkLabel(win, text="Текущий промпт:", font=ctk.CTkFont(size=11, weight="bold"),
            text_color=T).pack(anchor="w", padx=12, pady=(10, 2))
        prompt_text = pd.get("prompt", "")
        prompt_box = ctk.CTkTextbox(win, height=100, fg_color=BC, text_color=TD,
            font=ctk.CTkFont(size=10), wrap="word")
        prompt_box.pack(fill="x", padx=12, pady=(0, 6))
        prompt_box.insert("1.0", prompt_text)
        prompt_box.configure(state="disabled")

        ctk.CTkLabel(win, text="Что изменить (пожелания):", font=ctk.CTkFont(size=11, weight="bold"),
            text_color=T).pack(anchor="w", padx=12, pady=(4, 2))
        feedback_box = ctk.CTkTextbox(win, height=100, fg_color=BC, text_color=T,
            font=ctk.CTkFont(size=11), wrap="word")
        feedback_box.pack(fill="x", padx=12, pady=(0, 6))
        feedback_box.focus_set()

        status_lbl = ctk.CTkLabel(win, text="", font=ctk.CTkFont(size=10), text_color=G)
        status_lbl.pack(anchor="w", padx=12)

        def do_regen():
            feedback = feedback_box.get("1.0", "end").strip()
            if not feedback:
                status_lbl.configure(text="Введите пожелания!", text_color=E)
                return
            if not self.driver:
                if not self._ensure_driver():
                    status_lbl.configure(text="Браузер не подключён! Выбери профиль и запусти AdsPower.", text_color=E)
                    return
            btn.configure(state="disabled", text="Генерация...")
            status_lbl.configure(text="Открываем вкладку LLM...", text_color=G)

            def _run():
                try:
                    from core import regenerate_thumbnail

                    results = regenerate_thumbnail(
                        self.driver, prompt_text, feedback,
                        self.project_dir, log=self.log
                    )

                    if results:
                        for r in results:
                            new_img = {"variant": r.get("variant", 99), "image_path": r["image_path"]}
                            new_pd = {
                                "prompt": r.get("prompt", ""),
                                "text_line1": r.get("text_line1", ""),
                                "text_line2": r.get("text_line2", ""),
                                "source": r.get("service", "regen"),
                                "images": [new_img]
                            }
                            entry.setdefault("prompts", []).append(new_pd)
                        self.after(0, lambda: self._show_thumbs_in_tab(idea, generated))
                        self.after(0, win.destroy)
                        self.log(f"Перегенерировано {len(results)} превью!", "done")
                        play_sound("thumbs_done")
                    else:
                        self.after(0, lambda: status_lbl.configure(
                            text="Ошибка генерации. Попробуйте ещё раз.", text_color=E))
                        self.after(0, lambda: btn.configure(state="normal", text="Перегенерировать"))
                except Exception as e:
                    self.after(0, lambda: status_lbl.configure(
                        text=f"Ошибка: {e}", text_color=E))
                    self.after(0, lambda: btn.configure(state="normal", text="Перегенерировать"))

            threading.Thread(target=_run, daemon=True).start()

        btn = ctk.CTkButton(win, text="Перегенерировать", height=34,
            fg_color=A, hover_color=AH, font=ctk.CTkFont(size=12, weight="bold"),
            command=do_regen)
        btn.pack(fill="x", padx=12, pady=(8, 10))

    def _on_thumbs_done(self, idea, generated):
        chosen = []
        all_image_paths = set()

        # Collect ALL image paths and chosen ones
        for cb_vars, entry, flat in idea.get("_thumb_sels", []):
            for gi, (cbv, (idx, pd, img)) in enumerate(zip(cb_vars, flat)):
                ip = img.get("image_path", "")
                if ip:
                    all_image_paths.add(ip)
                if cbv.get():
                    chosen.append({
                        "title": entry.get("title", ""),
                        "prompt": pd.get("prompt", ""),
                        "text_line1": pd.get("text_line1", ""),
                        "text_line2": pd.get("text_line2", ""),
                        "image_path": ip,
                        "source": pd.get("source", ""),
                    })
        if not chosen:
            self.log("Выбери хотя бы 1 превью!", "err"); return
        if len(chosen) > 3:
            self.log("Максимум 3 превью!", "err"); return

        # Save chosen as PreviewA, PreviewB, PreviewC in idea's video_dir
        idea_video_dir = idea.get("_video_dir", "")
        if not idea_video_dir:
            idx = idea.get("_idx", 0)
            safe = "".join(c for c in idea.get("title", "")[:50] if c.isalnum() or c in " _-").strip()
            idea_video_dir = os.path.join(self.project_dir, f"video_{idx+1}_{safe}")
            os.makedirs(idea_video_dir, exist_ok=True)
            idea["_video_dir"] = idea_video_dir

        chosen_paths = set()
        labels = ["PreviewA", "PreviewB", "PreviewC"]
        for i, c in enumerate(chosen):
            src = c.get("image_path", "")
            if src and os.path.exists(src):
                ext = os.path.splitext(src)[1] or ".jpg"
                dst = os.path.join(idea_video_dir, f"{labels[i]}{ext}")
                try:
                    shutil.copy2(src, dst)
                    c["final_path"] = dst
                    chosen_paths.add(src)
                except Exception:
                    pass

        # Delete non-chosen thumbnails from disk
        deleted = 0
        for ip in all_image_paths:
            if ip not in chosen_paths and os.path.exists(ip):
                try:
                    os.remove(ip)
                    deleted += 1
                except Exception:
                    pass

        idea["_chosen_thumbs"] = chosen
        # Clear generated thumbs — only chosen remain
        idea["_generated_thumbs"] = generated
        self._save_idea_data(idea)
        if deleted:
            self.log(f"Удалено {deleted} неиспользуемых превью", "info")
        self.log(f"Сохранено {len(chosen)} превью: {', '.join(labels[:len(chosen)])}", "done")
        # Start research
        self._start_idea_research(idea)


if __name__=="__main__":
    App().mainloop()
