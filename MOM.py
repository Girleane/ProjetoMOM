import customtkinter as ctk
from tkinter import filedialog, messagebox
import pika
import json
import threading

# Configurações globais
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class SistemaModerno:
    def __init__(self, root):
        self.root = root
        self.root.title("Painel Distribuído")
        self.root.geometry("950x600")

        self.arquivo_path = ""
        self.stats = {}
        self.palavras_alvo = []
        self.executando = False

        # --- Layout ---
        self.root.grid_columnconfigure(1, weight=1)
        self.root.grid_rowconfigure(0, weight=1)

        # --- SIDEBAR (ESQUERDA) ---
        self.sidebar = ctk.CTkFrame(self.root, width=250, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        
        ctk.CTkLabel(self.sidebar, text="PROJETO MOM", font=("Roboto", 20, "bold")).pack(pady=30)

        self.btn_arq = ctk.CTkButton(self.sidebar, text="Selecionar Arquivo", fg_color="transparent", border_width=2, command=self.selecionar_arquivo)
        self.btn_arq.pack(pady=10, padx=20)
        
        self.lbl_arquivo = ctk.CTkLabel(self.sidebar, text="Nenhum arquivo...", text_color="gray")
        self.lbl_arquivo.pack(pady=5)

        self.ent_palavras = ctk.CTkEntry(self.sidebar, placeholder_text="java, erro, python...")
        self.ent_palavras.pack(pady=20, padx=20, fill="x")

        self.btn_start = ctk.CTkButton(self.sidebar, text="INICIAR PESQUISA", fg_color="#2ecc71", hover_color="#27ae60", command=self.iniciar_sistema)
        self.btn_start.pack(pady=10, padx=20, fill="x")

        # BOTÃO AJUSTADO
        self.btn_stop = ctk.CTkButton(self.sidebar, text="PARAR E LIMPAR TUDO", fg_color="#e74c3c", hover_color="#c0392b", command=self.parar_sistema)
        self.btn_stop.pack(pady=10, padx=20, fill="x")

        # --- ÁREA PRINCIPAL (DIREITA) ---
        self.main_frame = ctk.CTkFrame(self.root, corner_radius=15)
        self.main_frame.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(self.main_frame, text="DASHBOARD DE OCORRÊNCIAS", font=("Roboto", 18, "bold")).grid(row=0, column=0, pady=20)
        self.txt_dash = ctk.CTkTextbox(self.main_frame, font=("Consolas", 15), border_width=2)
        self.txt_dash.grid(row=1, column=0, padx=20, pady=20, sticky="nsew")

        self.iniciar_servicos_background()

    def selecionar_arquivo(self):
        self.arquivo_path = filedialog.askopenfilename(filetypes=[("Texto", "*.txt")])
        if self.arquivo_path:
            self.lbl_arquivo.configure(text=f"📄 {self.arquivo_path.split('/')[-1]}", text_color="#3498db")

    def iniciar_servicos_background(self):
        threading.Thread(target=self.worker_consumidor, daemon=True).start()
        threading.Thread(target=self.subscriber_dashboard, daemon=True).start()

    def worker_consumidor(self):
        try:
            conn = pika.BlockingConnection(pika.ConnectionParameters('localhost'))
            ch = conn.channel()
            ch.queue_declare(queue='fila_linhas')
            def callback(ch, method, properties, body):
                data = json.loads(body)
                texto = data['conteudo'].lower()
                counts = {k: texto.count(k.lower()) for k in data['keywords']}
                ch.exchange_declare(exchange='topico_resultados', exchange_type='fanout')
                ch.basic_publish(exchange='topico_resultados', routing_key='', body=json.dumps(counts))
            ch.basic_consume(queue='fila_linhas', on_message_callback=callback, auto_ack=True)
            ch.start_consuming()
        except: pass

    def subscriber_dashboard(self):
        try:
            conn = pika.BlockingConnection(pika.ConnectionParameters('localhost'))
            ch = conn.channel()
            ch.exchange_declare(exchange='topico_resultados', exchange_type='fanout')
            res = ch.queue_declare(queue='', exclusive=True)
            ch.queue_bind(exchange='topico_resultados', queue=res.method.queue)
            def callback(ch, method, properties, body):
                msg = json.loads(body)
                if msg == "RESET":
                    self.stats = {k: 0 for k in self.palavras_alvo}
                else:
                    for p, q in msg.items():
                        if p in self.stats: self.stats[p] += q
                self.root.after(0, self.atualizar_interface)
            ch.basic_consume(queue=res.method.queue, on_message_callback=callback, auto_ack=True)
            ch.start_consuming()
        except: pass

    def leitor_thread(self, tipo, palavras):
        try:
            conn = pika.BlockingConnection(pika.ConnectionParameters('localhost', heartbeat=600))
            ch = conn.channel()
            ch.queue_declare(queue='fila_linhas')
            with open(self.arquivo_path, 'r', encoding='utf-8') as f:
                for i, linha in enumerate(f):
                    if not self.executando: break # Para se o botão parar for clicado
                    if i % 2 == tipo:
                        ch.basic_publish(exchange='', routing_key='fila_linhas', 
                                         body=json.dumps({'conteudo': linha, 'keywords': palavras}))
            conn.close()
        except: pass

    def iniciar_sistema(self):
        if not self.arquivo_path or not self.ent_palavras.get():
            messagebox.showwarning("Aviso", "Selecione o arquivo e as palavras!")
            return
        self.executando = True
        self.palavras_alvo = [p.strip() for p in self.ent_palavras.get().split(',')]
        
        # Envia sinal de RESET via Broker
        conn = pika.BlockingConnection(pika.ConnectionParameters('localhost'))
        ch = conn.channel()
        ch.exchange_declare(exchange='topico_resultados', exchange_type='fanout')
        ch.basic_publish(exchange='topico_resultados', routing_key='', body=json.dumps("RESET"))
        conn.close()

        threading.Thread(target=self.leitor_thread, args=(0, self.palavras_alvo), daemon=True).start()
        threading.Thread(target=self.leitor_thread, args=(1, self.palavras_alvo), daemon=True).start()

    def parar_sistema(self):
        """Função ajustada para limpar filas e interface"""
        self.executando = False # Para as threads de leitura
        
        try:
            # 1. Conectar ao Broker para limpar a fila pendente
            conn = pika.BlockingConnection(pika.ConnectionParameters('localhost'))
            ch = conn.channel()
            
            # 2. Esvazia a fila de processamento (Purge) para não sobrar lixo
            ch.queue_purge(queue='fila_linhas')
            
            # 3. Envia sinal de RESET para limpar os dashboards inscritos
            ch.exchange_declare(exchange='topico_resultados', exchange_type='fanout')
            ch.basic_publish(exchange='topico_resultados', routing_key='', body=json.dumps("RESET"))
            
            conn.close()
        except Exception as e:
            print(f"Erro ao limpar broker: {e}")

        # 4. Limpeza local
        self.stats = {}
        self.txt_dash.delete('1.0', ctk.END)
        self.txt_dash.insert(ctk.END, ">>> Sistema parado e filas limpas.\n")
        messagebox.showinfo("Sucesso", "O processamento foi interrompido e as filas foram limpas.")

    def atualizar_interface(self):
        if not self.executando: return
        self.txt_dash.delete('1.0', ctk.END)
        for p, q in self.stats.items():
            status = "🔵" if q > 0 else "⚪"
            self.txt_dash.insert(ctk.END, f"{status} {p:<15} | {q:>5} ocorrências\n")

if __name__ == "__main__":
    app_root = ctk.CTk()
    app = SistemaModerno(app_root)
    app_root.mainloop()