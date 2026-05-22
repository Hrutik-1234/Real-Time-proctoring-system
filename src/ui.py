from tkinter import *
from tkinter import ttk

# Create the main window
root = Tk()
root.title("Proctoring System")  # Set window title

# Create a frame with padding
frm = ttk.Frame(root, padding=10)
frm.grid()  # Use grid layout for placing widgets

# Add a label inside the frame
label = ttk.Label(frm, text="Welcome to the Real-Time Proctoring System!")
label.grid(column=0, row=0, padx=10, pady=10)

# Run the GUI application
root.mainloop()
