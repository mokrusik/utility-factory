"""PDF Toolkit desktop UI."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
import sys, threading, queue, os
import engine

BG='#F2F4F7'; WHITE='#FFFFFF'; DARK='#142235'; MUTED='#596A7E'; NAV='#142235'; ACCENT='#176C62'; LINE='#DCE3EA'; SOFT='#E6F3EF'
FONT='Segoe UI' if sys.platform=='win32' else 'DejaVu Sans'
TOOLS={
 'merge':('Объединить PDF','Соберите несколько документов в один.','01','Добавьте PDF в нужном порядке. Один файл может содержать несколько страниц.'),
 'extract':('Извлечь страницы','Создайте отдельный PDF из нужных страниц.','02','Добавьте один документ и укажите номера страниц.'),
 'rotate':('Повернуть страницы','Исправьте ориентацию PDF без изменения исходника.','03','Добавьте один PDF. Можно повернуть все страницы или только выбранные.'),
 'images':('Фото в PDF','Соберите изображения в единый документ.','04','Добавьте JPG, PNG, WEBP, BMP или TIFF. Каждое изображение — одна страница.'),
 'compress':('Сжать PDF','Оптимизируйте структуру документа без ухудшения изображений.','05','Добавьте один PDF. Для уже оптимизированных файлов уменьшение может быть нулевым.')}

def label(parent,text='',size=11,color=DARK,bg=BG,bold=False,**kw):
    return tk.Label(parent,text=text,font=(FONT,size,'bold' if bold else 'normal'),fg=color,bg=bg,**kw)

def button(parent,text,command,primary=False,**kw):
    return tk.Button(parent,text=text,command=command,font=(FONT,10,'bold' if primary else 'normal'),bg=ACCENT if primary else WHITE,fg=WHITE if primary else DARK,activebackground='#12594F' if primary else SOFT,activeforeground=WHITE if primary else DARK,relief='flat',bd=0,padx=15,pady=9,cursor='hand2',**kw)

class App(tk.Tk):
    def __init__(self):
        super().__init__(); self.title('PDF Toolkit • Utility Factory'); self.geometry('1060x700'); self.minsize(890,650); self.configure(bg=BG)
        self.protocol('WM_DELETE_WINDOW',self.on_close)
        self.mode='merge'; self.paths=[]; self.busy=False; self.results=queue.Queue(); self.nav_buttons={}; self.last_out=None
        self.sidebar=tk.Frame(self,bg=NAV,width=245); self.sidebar.pack(side='left',fill='y'); self.sidebar.pack_propagate(False)
        brand=tk.Frame(self.sidebar,bg=NAV); brand.pack(fill='x',padx=20,pady=(30,28))
        label(brand,'U / F',19,'#80D6C1',NAV,True).pack(anchor='w'); label(brand,'PDF Toolkit',20,WHITE,NAV,True).pack(anchor='w',pady=(7,3)); label(brand,'UTILITY FACTORY   •   01',8,'#A9B7C7',NAV).pack(anchor='w')
        label(self.sidebar,'ИНСТРУМЕНТЫ',9,'#A9B7C7',NAV,True).pack(anchor='w',padx=20,pady=(8,9))
        for key,(title,_,num,_) in TOOLS.items():
            b=tk.Button(self.sidebar,text=f'{num}   {title}',anchor='w',font=(FONT,10),bg=NAV,fg='#E5EDF4',activebackground='#254054',activeforeground=WHITE,relief='flat',bd=0,padx=15,pady=12,cursor='hand2',command=lambda k=key:self.switch(k)); b.pack(fill='x',padx=9,pady=2); self.nav_buttons[key]=b
        foot=tk.Frame(self.sidebar,bg=NAV); foot.pack(side='bottom',fill='x',padx=20,pady=25)
        label(foot,'●  Локальная обработка',10,'#80D6C1',NAV,True).pack(anchor='w'); label(foot,'Файлы остаются на вашем ПК.\nБез регистрации и загрузки.',9,'#A9B7C7',NAV,justify='left').pack(anchor='w',pady=(7,0)); label(foot,'Версия 0.1.0  /  Preview',8,'#A9B7C7',NAV).pack(anchor='w',pady=(15,0))
        self.main=tk.Frame(self,bg=BG); self.main.pack(side='left',fill='both',expand=True,padx=28,pady=24)
        self.render(); self.after(100,self.poll)

    def switch(self,mode):
        if self.busy or mode==self.mode:return
        self.mode=mode; self.paths=[]; self.last_out=None; self.render()

    def render(self):
        for child in self.main.winfo_children():child.destroy()
        for k,b in self.nav_buttons.items():b.configure(bg='#254B50' if k==self.mode else NAV,fg=WHITE if k==self.mode else '#E5EDF4')
        title,subtitle,num,hint=TOOLS[self.mode]
        label(self.main,f'РАБОЧАЯ ОБЛАСТЬ  /  {num}',9,ACCENT,BG,True).pack(anchor='w')
        label(self.main,title,25,DARK,BG,True).pack(anchor='w',pady=(5,2)); label(self.main,subtitle,10,MUTED,BG,wraplength=650,justify='left').pack(anchor='w')
        panel=tk.Frame(self.main,bg=WHITE,highlightthickness=1,highlightbackground=LINE); panel.pack(fill='both',expand=True,pady=(18,12))
        top=tk.Frame(panel,bg=WHITE);top.pack(fill='x',padx=18,pady=(16,8))
        label(top,'1. Исходные файлы',13,DARK,WHITE,True).pack(side='left'); self.counter=label(top,'',9,MUTED,WHITE);self.counter.pack(side='right')
        label(panel,hint,10,MUTED,WHITE,wraplength=640,justify='left').pack(anchor='w',padx=18,pady=(0,12))
        toolbar=tk.Frame(panel,bg=WHITE);toolbar.pack(fill='x',padx=18)
        self.add_btn=button(toolbar,'+ Добавить файлы',self.add,True);self.add_btn.pack(side='left')
        self.controls=[]
        for txt,fn in [('↑',lambda:self.move(-1)),('↓',lambda:self.move(1)),('Удалить',self.remove),('Очистить',self.clear)]:
            b=button(toolbar,txt,fn);b.pack(side='left',padx=(4,0));self.controls.append(b)
        listing=tk.Frame(panel,bg=WHITE,highlightthickness=1,highlightbackground=LINE);listing.pack(fill='both',expand=True,padx=18,pady=(10,14))
        self.listbox=tk.Listbox(listing,bd=0,highlightthickness=0,background='#F8FAFC',foreground=DARK,selectbackground='#CEE9E2',selectforeground=DARK,font=(FONT,10),activestyle='none',height=5,exportselection=False)
        sc=ttk.Scrollbar(listing,orient='vertical',command=self.listbox.yview);self.listbox.configure(yscrollcommand=sc.set);sc.pack(side='right',fill='y');self.listbox.pack(side='left',fill='both',expand=True,padx=7,pady=7)
        self.selection=tk.StringVar(); self.angle=tk.StringVar(value='90'); self.layout=tk.StringVar(value='A4'); self.quality=tk.StringVar(value='90')
        if self.mode in ('extract','rotate','images'):
            opts=tk.Frame(panel,bg=WHITE);opts.pack(fill='x',padx=18,pady=(0,14))
            label(opts,'2. Настройки',13,DARK,WHITE,True).pack(anchor='w',pady=(0,8))
            row=tk.Frame(opts,bg=WHITE);row.pack(fill='x')
            if self.mode in ('extract','rotate'):
                label(row,'Страницы:',10,MUTED,WHITE).pack(side='left'); entry=ttk.Entry(row,textvariable=self.selection,width=20);entry.pack(side='left',padx=(8,12)); self.controls.append(entry)
                if self.mode=='rotate':
                    label(row,'Угол:',10,MUTED,WHITE).pack(side='left'); cb=ttk.Combobox(row,textvariable=self.angle,values=['90','180','270'],width=5,state='readonly');cb.pack(side='left',padx=8)
                label(opts,'Например: 1-3, 5, 8.'+(' Пустое поле — все страницы.' if self.mode=='rotate' else ''),9,MUTED,WHITE).pack(anchor='w',pady=(5,0))
            else:
                label(row,'Формат:',10,MUTED,WHITE).pack(side='left'); ttk.Combobox(row,textvariable=self.layout,values=['A4','Исходный'],width=12,state='readonly').pack(side='left',padx=(8,15));label(row,'Качество JPEG:',10,MUTED,WHITE).pack(side='left');ttk.Combobox(row,textvariable=self.quality,values=['70','80','90','95'],width=5,state='readonly').pack(side='left',padx=8)
        self.status=label(self.main,'Добавьте файлы, чтобы начать.',10,MUTED,BG,wraplength=640,justify='left');self.status.pack(anchor='w',pady=(0,8))
        bottom=tk.Frame(self.main,bg=BG);bottom.pack(fill='x');self.run_btn=button(bottom,'Сохранить результат  →',self.run,True);self.run_btn.pack(side='right');self.open_btn=button(bottom,'Открыть папку',self.open_folder);self.open_btn.pack(side='left');self.open_btn.configure(state='disabled');
        label(self.main,'Исходные файлы не изменяются.',9,MUTED,BG).pack(anchor='w',pady=(9,0));self.refresh()

    def refresh(self,select=None):
        self.listbox.delete(0,'end')
        for i,p in enumerate(self.paths):
            size=Path(p).stat().st_size/1024 if Path(p).exists() else 0
            self.listbox.insert('end',f'{i+1:02d}   {Path(p).name}   ·   {size:,.1f} КБ')
        if not self.paths:self.listbox.insert('end','    Пока нет файлов')
        elif select is not None:self.listbox.selection_set(select);self.listbox.see(select)
        self.counter.configure(text=f'Файлов: {len(self.paths)}')
        minimum=2 if self.mode=='merge' else 1
        self.run_btn.configure(state='normal' if len(self.paths)>=minimum and not self.busy else 'disabled')
        self.status.configure(text='Готово к обработке.' if len(self.paths)>=minimum else 'Добавьте файлы, чтобы начать.',fg=MUTED)

    def add(self):
        if self.busy:return
        types=[('Изображения','*.jpg *.jpeg *.png *.webp *.bmp *.tiff *.tif')] if self.mode=='images' else [('PDF','*.pdf')]
        if self.mode in ('merge','images'):
            chosen=filedialog.askopenfilenames(filetypes=types,parent=self)
            self.paths.extend(p for p in chosen if p not in self.paths)
        else:
            p=filedialog.askopenfilename(filetypes=types,parent=self)
            if p:self.paths=[p]
        self.refresh()
    def remove(self):
        if self.busy or not self.paths:return
        for i in reversed(self.listbox.curselection()): self.paths.pop(i)
        self.refresh()
    def clear(self):
        if not self.busy:self.paths=[];self.refresh()
    def move(self,delta):
        if self.busy or len(self.paths)<2 or not self.listbox.curselection():return
        i=self.listbox.curselection()[0];j=i+delta
        if 0<=j<len(self.paths):self.paths[i],self.paths[j]=self.paths[j],self.paths[i];self.refresh(j)
    def run(self):
        if self.busy:return
        if self.mode=='extract' and not self.selection.get().strip():messagebox.showerror('Страницы','Укажите номера страниц.',parent=self);return
        out=filedialog.asksaveasfilename(defaultextension='.pdf',filetypes=[('PDF','*.pdf')],initialfile={'merge':'merged.pdf','extract':'pages.pdf','rotate':'rotated.pdf','images':'photos.pdf','compress':'optimized.pdf'}[self.mode],parent=self)
        if not out:return
        mode=self.mode;paths=self.paths[:];selection=self.selection.get();angle=int(self.angle.get());layout='a4' if self.layout.get()=='A4' else 'original';quality=int(self.quality.get())
        self.busy=True; self.run_btn.configure(state='disabled');self.add_btn.configure(state='disabled');self.status.configure(text='Обрабатываем файлы…',fg=ACCENT)
        def work():
            try:
                if mode=='merge':msg=engine.merge(paths,out)
                elif mode=='extract':msg=engine.extract(paths[0],out,selection)
                elif mode=='rotate':msg=engine.rotate(paths[0],out,angle,selection)
                elif mode=='images':msg=engine.images_to_pdf(paths,out,layout,quality)
                else:msg=engine.compress(paths[0],out)
                self.results.put((True,msg,out))
            except Exception as e:self.results.put((False,str(e),None))
        threading.Thread(target=work,daemon=True).start()
    def poll(self):
        try:
            ok,msg,out=self.results.get_nowait();self.busy=False;self.add_btn.configure(state='normal');self.refresh();self.status.configure(text=msg,fg=ACCENT if ok else '#A52B36')
            if ok:self.last_out=out;self.open_btn.configure(state='normal')
            else:messagebox.showerror('Не удалось обработать PDF',msg,parent=self)
        except queue.Empty:pass
        self.after(100,self.poll)
    def on_close(self):
        if self.busy:
            messagebox.showinfo('Обработка','Дождитесь завершения сохранения.',parent=self)
        else:self.destroy()
    def open_folder(self):
        if not self.last_out:return
        folder=str(Path(self.last_out).parent)
        if sys.platform=='win32':os.startfile(folder)
        else:
            import subprocess
            subprocess.Popen(['open' if sys.platform=='darwin' else 'xdg-open',folder])

if __name__=='__main__':App().mainloop()
