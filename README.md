# Database Workshop (DB Coolie)

**Author:** Dhinakar  <img src="https://custom-icon-badges.demolab.com/badge/Veiyon-red.svg?logo=veiyon&logoColor=white&style=flat-square&label=Karan&labelColor=%23555555" width="50" height="50%"><br> 
**Team:** Techscription <a href="https://techscription.com/"> <img alt="Static Badge" src="https://custom-icon-badges.demolab.com/badge/Techscription-red.svg?logo=techscription&logoColor=white&style=flat-square&label=Team&labelColor=%235D5D5D" width="50" height="50%"> </a>

---

## **Overview**

**Database Coolie** is a **Python Tkinter GUI application** for managing MySQL databases on XAMPP. The application provides an easy-to-use interface for **importing, exporting, and deleting database tables**. It supports **large SQL files**, dynamic table fetching, and includes a **custom logo and application icon**.

---

## **Features**

- **Import SQL Files**  
  - Import large SQL files into a specified MySQL database.  
  - Pre-check for existing tables and show warnings to prevent accidental overwrites.  
  - Automatically create the database if it does not exist.  

- **Export Tables**  
  - Select and export existing tables from a database.  
  - Exported files are saved to a chosen folder.  

- **Delete Tables**  
  - Choose and delete tables safely with confirmation prompts.  

- **Dynamic Table Management**  
  - Table names are fetched from the database dynamically.  
  - Easy-to-use dropdowns for selecting tables.  

- **Xampp Mechanic Repairing DB Erros**  
  - Sortout the "MySQL Unexpectedly shutdown" Error with one click.

- **Custom Branding**  
  - Supports custom logo (`logo.png`) in GUI.  
  - Custom favicon (`icon.ico`) for the executable.  

- **Large File Support**  
  - Uses MySQL command-line client to handle large SQL files efficiently.  

---

## **Requirements**

- Python 3.7 or higher  
- Tkinter (usually included with Python)  
- mysql-connector-python  
- PyInstaller (for building `.exe`)  

Install dependencies with:

```bash
pip install mysql-connector-python pyinstaller

