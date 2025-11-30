import customtkinter as ctk
from tkinter import messagebox
import sqlite3
import os
import datetime
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

class ControlePecasDefeito:
    def __init__(self, root):
        self.root = root
        self.root.title("Controle de Peças com Defeito")
        self.root.geometry("600x520")

        # Banco de dados com serial único
        self.conn = sqlite3.connect("pecas_defeito.db")
        self.cursor = self.conn.cursor()
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS pecas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                material TEXT,
                defeito TEXT,
                serial TEXT UNIQUE,
                site TEXT,
                data_criacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        self.conn.commit()

        # Frame de entrada
        frame_entrada = ctk.CTkFrame(root)
        frame_entrada.pack(padx=10, pady=10, fill="x")

        ctk.CTkLabel(frame_entrada, text="Material:").grid(row=0, column=0, sticky="e", padx=5, pady=5)
        self.material_entry = ctk.CTkEntry(frame_entrada, width=300)
        self.material_entry.grid(row=0, column=1, padx=5, pady=5)

        ctk.CTkLabel(frame_entrada, text="Defeito:").grid(row=1, column=0, sticky="e", padx=5, pady=5)
        self.defeito_entry = ctk.CTkEntry(frame_entrada, width=300)
        self.defeito_entry.grid(row=1, column=1, padx=5, pady=5)

        ctk.CTkLabel(frame_entrada, text="Serial:").grid(row=2, column=0, sticky="e", padx=5, pady=5)
        self.serial_entry = ctk.CTkEntry(frame_entrada, width=300)
        self.serial_entry.grid(row=2, column=1, padx=5, pady=5)

        ctk.CTkLabel(frame_entrada, text="Site:").grid(row=3, column=0, sticky="e", padx=5, pady=5)
        self.site_entry = ctk.CTkEntry(frame_entrada, width=300)
        self.site_entry.grid(row=3, column=1, padx=5, pady=5)

        self.adicionar_btn = ctk.CTkButton(frame_entrada, text="Adicionar Peça", command=self.adicionar_peca)
        self.adicionar_btn.grid(row=4, column=0, columnspan=2, pady=10)
        
        # Campo para remover peça pelo serial
        ctk.CTkLabel(frame_entrada, text="Serial para Remover:").grid(row=5, column=0, sticky="e", padx=5, pady=5)
        self.serial_remover_entry = ctk.CTkEntry(frame_entrada, width=300)
        self.serial_remover_entry.grid(row=5, column=1, padx=5, pady=5)

        self.remover_btn = ctk.CTkButton(frame_entrada, text="Remover Peça", command=self.remover_peca)
        self.remover_btn.grid(row=6, column=0, columnspan=2, pady=10)

        # Lista de peças
        frame_lista = ctk.CTkFrame(root)
        frame_lista.pack(padx=10, pady=5, fill="both", expand=True)

        self.lista_box = ctk.CTkTextbox(frame_lista, width=580, height=150)
        self.lista_box.pack(side="left", fill="both", expand=True)

        scrollbar = ctk.CTkScrollbar(frame_lista, command=self.lista_box.yview)
        scrollbar.pack(side="right", fill="y")
        self.lista_box.configure(yscrollcommand=scrollbar.set)

        # Frame para PDF personalizado
        frame_pdf = ctk.CTkFrame(root)
        frame_pdf.pack(pady=5)

        ctk.CTkLabel(frame_pdf, text="Gerar PDF dos últimos X dias:").pack(side="left", padx=5)

        self.dias_entry = ctk.CTkEntry(frame_pdf, width=60)
        self.dias_entry.pack(side="left", padx=5)
        self.dias_entry.insert(0, "3")  # valor padrão

        self.pdf_dias_btn = ctk.CTkButton(frame_pdf, text="Gerar PDF", command=self.gerar_pdf_com_dias)
        self.pdf_dias_btn.pack(side="left", padx=5)

        # Mensagem
        self.mensagem_label = ctk.CTkLabel(root, text="", text_color="green", font=ctk.CTkFont(size=12, weight="bold"))
        self.mensagem_label.pack(pady=5)

        self.atualizar_lista_box()

    def adicionar_peca(self):
        material = self.material_entry.get().strip()
        defeito = self.defeito_entry.get().strip()
        serial = self.serial_entry.get().strip().upper()
        site = self.site_entry.get().strip()

        if not material or not defeito or not serial or not site:
            messagebox.showwarning("Campos vazios", "Preencha todos os campos.")
            return

        try:
            self.cursor.execute("""
                INSERT INTO pecas (material, defeito, serial, site)
                VALUES (?, ?, ?, ?)
            """, (material, defeito, serial, site))
            self.conn.commit()
        except sqlite3.IntegrityError:
            messagebox.showerror("Serial duplicado", f"O serial '{serial}' já foi cadastrado.")
            return

        self.material_entry.delete(0, ctk.END)
        self.defeito_entry.delete(0, ctk.END)
        self.serial_entry.delete(0, ctk.END)
        self.site_entry.delete(0, ctk.END)

        self.mensagem_label.configure(text="Peça adicionada com sucesso!", text_color="green")
        self.root.after(3000, lambda: self.mensagem_label.configure(text=""))

        self.atualizar_lista_box()

    def remover_peca(self):
        serial_remover = self.serial_remover_entry.get().strip().upper()
        if not serial_remover:
            messagebox.showwarning("Campo vazio", "Digite o serial da peça a ser removida.")
            return

        self.cursor.execute("SELECT id FROM pecas WHERE serial = ?", (serial_remover,))
        resultado = self.cursor.fetchone()
        if resultado is None:
            messagebox.showerror("Erro", f"Nenhuma peça encontrada com o serial '{serial_remover}'.")
            return

        # Confirmar remoção
        if not messagebox.askyesno("Confirmar", f"Tem certeza que deseja remover a peça com serial '{serial_remover}'?"):
            return

        self.cursor.execute("DELETE FROM pecas WHERE serial = ?", (serial_remover,))
        self.conn.commit()

        self.serial_remover_entry.delete(0, ctk.END)

        self.mensagem_label.configure(text=f"Peça com serial '{serial_remover}' removida.", text_color="red")
        self.root.after(3000, lambda: self.mensagem_label.configure(text=""))

        self.atualizar_lista_box()
    
    def atualizar_lista_box(self):
        self.lista_box.delete("1.0", "end")
        self.cursor.execute("SELECT material, defeito, serial, site, data_criacao FROM pecas ORDER BY id DESC LIMIT 20")
        for row in self.cursor.fetchall():
            material, defeito, serial, site, data = row
            peca_info = f"Material: {material} - Defeito: {defeito} - Serial: {serial} - Site: {site} - Data: {data}\n"
            self.lista_box.insert("end", peca_info)

    def gerar_pdf_com_dias(self):
        try:
            dias = int(self.dias_entry.get())
            if dias <= 0:
                raise ValueError
            self.salvar_em_pdf_dias_atras(dias)
        except ValueError:
            messagebox.showerror("Erro", "Digite um número válido de dias (inteiro positivo).")

    def salvar_em_pdf_dias_atras(self, dias):
        limite = datetime.datetime.now() - datetime.timedelta(days=dias)
        limite_str = limite.isoformat(sep=' ')
        self.cursor.execute("""
            SELECT material, defeito, serial, site, data_criacao 
            FROM pecas 
            WHERE data_criacao >= ?
        """, (limite_str,))
        pecas = self.cursor.fetchall()

        if not pecas:
            messagebox.showinfo("Sem dados", f"Nenhuma peça cadastrada nos últimos {dias} dias.")
            return

        data_str = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        diretorio = "pecas_pdf"
        os.makedirs(diretorio, exist_ok=True)
        caminho_pdf = os.path.join(diretorio, f"pecas_defeito_{data_str}.pdf")

        c = canvas.Canvas(caminho_pdf, pagesize=A4)
        largura, altura = A4

        # Caminho da imagem da marca d'água
        marca_dagua_path = "mobit.jpg"
        try:
            marca_dagua = ImageReader(marca_dagua_path)
            largura_img = 300
            altura_img = 300
            x_img = (largura - largura_img) / 2
            y_img = (altura - altura_img) / 2

            # Tenta definir transparência (se suportado)
            try:
                c.setFillAlpha(0.1)
            except AttributeError:
                pass

            c.drawImage(marca_dagua, x_img, y_img, width=largura_img, height=altura_img, mask='auto')

            # Voltar para opacidade normal
            try:
                c.setFillAlpha(1)
            except AttributeError:
                pass
        except Exception as e:
            print(f"Erro ao carregar marca d'água: {e}")

        text_obj = c.beginText(50, altura - 50)
        text_obj.setFont("Helvetica", 12)
        text_obj.textLine(f"Peças com Defeito - Últimos {dias} dias")
        text_obj.textLine("")

        for i, (material, defeito, serial, site, data) in enumerate(pecas, start=1):
            text_obj.textLines([
                f"{i}. Material: {material}",
                f"   Defeito: {defeito}",
                f"   Serial: {serial}",
                f"   Site: {site}",
                f"   Data: {data}",
                ""
            ])
            if text_obj.getY() <= 50:
                c.drawText(text_obj)
                c.showPage()

                # Marca d'água na nova página
                try:
                    c.setFillAlpha(0.1)
                except AttributeError:
                    pass
                try:
                    c.drawImage(marca_dagua, x_img, y_img, width=largura_img, height=altura_img, mask='auto')
                except Exception as e:
                    print(f"Erro ao desenhar marca d'água na nova página: {e}")
                try:
                    c.setFillAlpha(1)
                except AttributeError:
                    pass

                text_obj = c.beginText(50, altura - 50)
                text_obj.setFont("Helvetica", 12)

        c.drawText(text_obj)
        c.save()

        self.mensagem_label.configure(text=f"PDF salvo em: {caminho_pdf}", text_color="green")
        self.root.after(10000, lambda: self.mensagem_label.configure(text=""))


if __name__ == "__main__":
    root = ctk.CTk()
    app = ControlePecasDefeito(root)
    root.mainloop()
