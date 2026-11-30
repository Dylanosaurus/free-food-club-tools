# Free Food Club Tools

Python tools I built (with AI assistance) while running the UMN Free Food Club (Jan–Oct 2025). The club shared dozens of free food events a day from student groups and campus organizations through a Google Calendar and daily Instagram stories, and grew to 5,000+ followers.

| Folder | What it does |
|---|---|
| [`heatmap/`](heatmap) | Cleans a Google Calendar export (881 events over 14 weeks) and builds a heatmap of the peak times of the week for free food. |
| [`flyer-ocr/`](flyer-ocr) | Reads event details (title, date, time, location) from flyer images with OCR so events can be added to the calendar faster. |
| [`acronym-quizlet/`](acronym-quizlet) | Builds a list of student organization names and acronyms, used to make a Quizlet so people could learn the acronyms that appear in event titles. |

## Results

![Average events by time of week](heatmap/weekly_heatmap_average.png)

## About the data

The raw calendar export, flyer images, and OCR output are **not** included. They contain contact details for students and organizers. `heatmap/weekly_heatmap.csv` holds only the summary counts the heatmap is built from.
