import tkinter as tk
from tkinter import ttk, messagebox
import firebase_admin
from firebase_admin import credentials, firestore
from decrypt import simple_decrypt
import win32api
import win32con
import json

# --- Firebase 설정 ---
SERVICE_ACCOUNT_KEY_PATH = "service_key.json"
DATABASE_URL = "https://joybank-9636f.firebaseio.com"
CONFIG_FILE = "config.json"
# --------------------

class PosApp:
    def __init__(self, root):
        self.root = root
        self.root.title("JoyBank POS")
        self.root.geometry("500x650")
        self.root.configure(bg='#2E2E2E')

        # 스타일 설정
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('.', background='#2E2E2E', foreground='white', font=('Gulim', 12))
        style.configure('TButton', background='#555555', foreground='white', padding=10, font=('Gulim', 12))
        style.map('TButton', background=[('active', '#666666')])
        style.configure('TLabel', background='#2E2E2E', foreground='white', font=('Gulim', 12))
        style.configure('TEntry', fieldbackground='#555555', foreground='white', insertcolor='white', font=('Gulim', 12))
        
        # 채도 낮은 버튼 색상
        style.configure("Red.TButton", background="#d9534f", foreground="white", font=('Gulim', 16, 'bold'), padding=15)
        style.map("Red.TButton", background=[('active', '#c9302c')])
        style.configure("Yellow.TButton", background="#f0ad4e", foreground="black", font=('Gulim', 16, 'bold'), padding=15)
        style.map("Yellow.TButton", background=[('active', '#ec971f')])
        style.configure("LightYellow.TButton", background="#FFFFE0", foreground="black", font=('Gulim', 16, 'bold'), padding=15)
        style.map("LightYellow.TButton", background=[('active', '#FFFFBF')])

        style.configure('Keypad.TButton', font=('Gulim', 18, 'bold'))

        self.db = None
        self.recipient_account_number = None
        self.initialize_firebase()
        self.load_recipient_account()
        self.create_widgets()

    def load_recipient_account(self):
        try:
            with open(CONFIG_FILE, 'r') as f:
                config = json.load(f)
                self.recipient_account_number = config.get('recipient_account_number')
        except (FileNotFoundError, json.JSONDecodeError):
            self.recipient_account_number = "YOUR_DEFAULT_ACCOUNT_NUMBER"
            self.save_recipient_account()

    def save_recipient_account(self):
        with open(CONFIG_FILE, 'w') as f:
            json.dump({'recipient_account_number': self.recipient_account_number}, f, indent=4)

    def initialize_firebase(self):
        try:
            cred = credentials.Certificate(SERVICE_ACCOUNT_KEY_PATH)
            if not firebase_admin._apps:
                firebase_admin.initialize_app(cred, {'databaseURL': DATABASE_URL})
            self.db = firestore.client()
        except Exception as e:
            self.show_custom_dialog("Firebase 연결 오류", f"Firebase 연결에 실패했습니다.\n\n오류: {e}")
            self.root.quit()

    def create_widgets(self):
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        title_frame = ttk.Frame(main_frame)
        title_frame.pack(pady=(5, 10), fill=tk.X)

        title_label = ttk.Label(title_frame, text="간편 결제 POS 단말기", font=('Gulim', 24, 'bold'), justify='center')
        title_label.pack(side=tk.LEFT, expand=True)

        settings_button = ttk.Button(title_frame, text="설정", command=self.open_settings_window, style='TButton')
        settings_button.pack(side=tk.RIGHT)

        self.description_var = tk.StringVar(value="POS 결제")
        description_entry = ttk.Entry(main_frame, textvariable=self.description_var, justify='center', font=('Gulim', 20))
        description_entry.pack(pady=(5,0), padx=10, fill=tk.X, ipady=5)

        self.amount_var = tk.StringVar(value="0")
 
        self.amount_display = tk.Entry(main_frame, textvariable=self.amount_var, font=('Gulim', 35, 'bold'), bg='white', fg='black', justify='right', state='readonly', readonlybackground='white', bd=0)
        self.amount_display.pack(pady=(5, 5), padx=10, fill=tk.X, ipady=10)

        keypad_frame = ttk.Frame(main_frame)
        keypad_frame.pack(pady=5, fill=tk.BOTH, expand=True)

        buttons = ['7', '8', '9', '4', '5', '6', '1', '2', '3', '00', '0', '000']
        for i, button_text in enumerate(buttons):
            row, col = divmod(i, 3)
            action = lambda x=button_text: self.on_keypad_click(x)
            ttk.Button(keypad_frame, text=button_text, command=action, style='Keypad.TButton').grid(row=row, column=col, sticky="nsew", padx=5, pady=5)

        for i in range(4):
            keypad_frame.rowconfigure(i, weight=1)
        for i in range(3):
            keypad_frame.columnconfigure(i, weight=1)

        bottom_button_frame = ttk.Frame(main_frame)
        bottom_button_frame.pack(pady=10, fill=tk.X)

        exit_button = ttk.Button(bottom_button_frame, text="종료", command=self.deactivate_display, style="Red.TButton")
        exit_button.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)

        clear_button = ttk.Button(bottom_button_frame, text="재입력", command=self.clear_amount, style="Yellow.TButton")
        clear_button.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)

        enter_button = ttk.Button(bottom_button_frame, text="입력", command=self.open_account_dialog, style="LightYellow.TButton")
        enter_button.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)

    def open_settings_window(self):
        settings_window = tk.Toplevel(self.root)
        settings_window.title("설정")
        settings_window.geometry("400x200")
        settings_window.configure(bg='#2E2E2E')
        settings_window.grab_set()

        label = ttk.Label(settings_window, text="수신자 계좌번호:", font=('Gulim', 12))
        label.pack(pady=10)

        account_var = tk.StringVar(value=self.recipient_account_number)
        entry = ttk.Entry(settings_window, textvariable=account_var, font=('Gulim', 12), width=30)
        entry.pack(pady=5, padx=10)

        def validate_account():
            account_num = account_var.get()
            if not account_num:
                self.show_custom_dialog("유효성 검사", "계좌번호가 비어있습니다. 받는 사람 없이 설정됩니다.")
                save_button.config(state=tk.NORMAL)
                return

            accounts_ref = self.db.collection_group('accounts').where('accountNumber', '==', account_num)
            docs = list(accounts_ref.stream())
            if docs:
                self.show_custom_dialog("유효성 검사", "계좌번호가 확인되었습니다.")
                save_button.config(state=tk.NORMAL)
            else:
                self.show_custom_dialog("유효성 검사 오류", "존재하지 않는 계좌번호입니다.")
                save_button.config(state=tk.DISABLED)

        validate_button = ttk.Button(settings_window, text="유효성 검사", command=validate_account)
        validate_button.pack(pady=5)

        def save_and_close():
            self.recipient_account_number = account_var.get()
            self.save_recipient_account()
            settings_window.destroy()

        save_button = ttk.Button(settings_window, text="저장", command=save_and_close, state=tk.DISABLED)
        save_button.pack(pady=10)

        # Initial validation check
        validate_account()

    def show_custom_dialog(self, title, message):
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.geometry("380x180")
        dialog.configure(bg='#333333')
        dialog.grab_set()

        message_label = ttk.Label(dialog, text=message, font=('Gulim', 12), wraplength=360, justify=tk.CENTER)
        message_label.pack(pady=20, padx=10, expand=True, fill=tk.BOTH)

        ok_button = ttk.Button(dialog, text="확인", command=dialog.destroy)
        ok_button.pack(pady=10, ipadx=20)
        dialog.transient(self.root)
        dialog.wait_window(dialog)

    def set_english_keyboard_layout(self):
        try:
            win32api.LoadKeyboardLayout('00000409', win32con.KLF_ACTIVATE)
        except Exception as e:
            print(f"Failed to set keyboard layout: {e}")

    def set_korean_keyboard_layout(self, event=None):
        try:
            win32api.LoadKeyboardLayout('00000412', win32con.KLF_ACTIVATE)
        except Exception as e:
            print(f"Failed to set keyboard layout to Korean: {e}")

    def open_account_dialog(self):
        amount_str = self.amount_var.get()
        amount_val = int(amount_str.replace(",", ""))

        if amount_val <= 0:
            self.show_custom_dialog("금액 오류", "결제할 금액을 먼저 입력해주세요.")
            return

        self.set_english_keyboard_layout()
        dialog = tk.Toplevel(self.root)
        dialog.title("결재하기")
        dialog.geometry("450x150")
        dialog.configure(bg='#2E2E2E')
        dialog.grab_set()
        dialog.bind("<Destroy>", self.set_korean_keyboard_layout)

        amount_label = ttk.Label(dialog, text=f"결제할 금액: {amount_str}원", font=('Gulim', 14))
        amount_label.pack(pady=10)

        account_label = ttk.Label(dialog, text="")
        account_label.pack(pady=5)

        account_var = tk.StringVar()
        account_entry = tk.Entry(dialog, textvariable=account_var, font=('Gulim', 14), justify='center', bg='#2E2E2E', fg='#2E2E2E', bd=0, insertbackground='white')
        account_entry.pack(pady=5, padx=10, fill=tk.X)
        account_entry.focus_set()

        account_var.trace_add('write', lambda name, index, mode: self.check_account_length(dialog, account_var))

    def check_account_length(self, dialog, var):
        account_number = var.get()
        if len(account_number) >= 13:
            dialog.destroy()
            self.process_payment(account_number)

    def deactivate_display(self):
        self.amount_display.configure(readonlybackground='black', fg='black')
        self.amount_var.set("0")
        self.description_var.set("POS 결제")

    def clear_amount(self):
        self.amount_display.configure(readonlybackground='white', fg='black')
        self.amount_var.set("0")

    def on_keypad_click(self, value):
        if self.amount_display.cget('readonlybackground') == 'black':
            self.amount_display.configure(readonlybackground='white', fg='black')

        current_amount_str = self.amount_var.get().replace(",", "")
        
        if current_amount_str == "0" and value not in ['00', '000']:
            new_amount_str = value
        else:
            new_amount_str = current_amount_str + value

        try:
            new_amount_int = int(new_amount_str)
            self.amount_var.set(f"{new_amount_int:,}")
        except ValueError:
            pass

    def show_progress_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("처리 중")
        dialog.geometry("300x150")
        dialog.configure(bg='#2E2E2E')
        dialog.grab_set()
        
        label = ttk.Label(dialog, text="결제를 처리하고 있습니다...", font=('Gulim', 12))
        label.pack(pady=10)
        
        progress_bar = ttk.Progressbar(dialog, mode='indeterminate')
        progress_bar.pack(pady=10, padx=20, fill=tk.X)
        progress_bar.start(10)
        return dialog

    def process_payment(self, account_id_from_input):
        if self.amount_display.cget('readonlybackground') == 'black':
            return

        try:
            amount_to_withdraw = int(self.amount_var.get().replace(",", ""))
            if amount_to_withdraw <= 0:
                raise ValueError("결제할 금액은 1원 이상이어야 합니다.")

            decrypted_account_id = simple_decrypt(account_id_from_input)

            sender_accounts_ref = self.db.collection_group('accounts').where(field_path='accountNumber', op_string='==', value=decrypted_account_id)
            sender_account_docs = sender_accounts_ref.stream()
            sender_account_doc = next(sender_account_docs, None)
            if sender_account_doc is None:
                raise Exception("보내는 사람의 계좌를 찾을 수 없습니다.")
            sender_account_ref = sender_account_doc.reference

            progress_dialog = self.show_progress_dialog()
            self.root.after(1500, lambda: self.execute_payment_transaction(sender_account_ref, amount_to_withdraw, progress_dialog))

        except Exception as e:
            self.show_custom_dialog("결제 오류", str(e))

    def execute_payment_transaction(self, sender_account_ref, amount_to_withdraw, progress_dialog):
        try:
            @firestore.transactional
            def update_accounts_and_log(transaction, sender_ref, amount):
                sender_snapshot = sender_ref.get(transaction=transaction)

                if not sender_snapshot.exists:
                    raise Exception("보내는 사람의 계좌를 찾을 수 없습니다.")

                sender_balance = sender_snapshot.get("balance")
                if sender_balance < amount:
                    raise Exception("잔액이 부족합니다.")

                new_sender_balance = sender_balance - amount
                
                sender_name = sender_snapshot.to_dict().get('name') or "이름없음"

                transaction.update(sender_ref, {"balance": new_sender_balance})

                # Log for sender
                sender_user_doc_ref = sender_ref.parent.parent
                new_sender_transaction_ref = sender_user_doc_ref.collection('transactions').document()
                description = self.description_var.get() or "POS 결제"
                transaction.set(new_sender_transaction_ref, {
                    'amount': amount, 'balance_after': new_sender_balance, 'description': description,
                    'is_deposit': False, 'recipientName': "JoyBank POS",
                    'senderName': sender_name, 'timestamp': firestore.SERVER_TIMESTAMP, 'type': 'PAYMENT'
                })

            transaction = self.db.transaction()
            update_accounts_and_log(transaction, sender_account_ref, amount_to_withdraw)

            success_message = f"{amount_to_withdraw:,}원 결제가 완료되었습니다."
            progress_dialog.destroy()
            self.show_custom_dialog("결제 완료", success_message)

        except Exception as e:
            progress_dialog.destroy()
            self.show_custom_dialog("결제 오류", str(e))
        finally:
            self.deactivate_display()

if __name__ == "__main__":
    root = tk.Tk()
    app = PosApp(root)
    root.mainloop()