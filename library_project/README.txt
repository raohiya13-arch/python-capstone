Library Management System with Usage Insights  (CSE101 Capstone)
Hiya Rao | 2601730228 | B.Tech CSE (AI/ML)

HOW TO RUN
1. Install the libraries once:   pip install pandas numpy matplotlib seaborn
2. (Optional) make fresh sample data:   python data_generator.py
3. Start the program:   python main.py
   - Menu option 9 runs the Pandas analysis, shows the charts and writes insights.txt
4. Charts for the report are saved in the charts/ folder.

FILES
models.py          Book, Member, StudentMember, FacultyMember + custom exceptions
library.py         Library class (issue, return, search, overdue)
utils.py           validation + frequency count, duplicate detection, recursive binary search
storage.py         JSON / CSV saving and loading (generator: read_transactions)
analysis.py        Pandas cleaning, NumPy stats, 4 charts, insights.txt
data_generator.py  creates the sample data (57 books, 40 members, 214 loan rows)
make_diagrams.py   draws the flowchart and class diagram used in the report
main.py            menu-driven main program
