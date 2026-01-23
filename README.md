# SynMax Python Take Home

Solution for SynMax Python Take Home Assignment written with Python, Docker and docker-compose.

# BLUF

Here is what is being looked for in the solution and where to find it:

1. Your files containing web scraping and DB loading code for Part One.

> See code in `/webscraper/` directory

2. Your python files containing your API written in Part 2.

> See code in `/api/` directory

3. All necessary information to spin up the API locally.

> Quick start instructions are in this README.md file below

4. The sqlite.db file containing the web scraped data

> Can open `database/wells.db` with any sqlite viewer 

5. A csv file containing a list of API numbers returned by your API polygon endpoint for this

> Can open polygon_results.csv in the root directory


# Quick Start Instructions

## Starting API
1. Start the api running `docker-compose up -d api` in the root directory.
1. API is now running on http://localhost:8000, you can go there for a health check.
1. You can access the API swagger documentation and run REST queries at http://localhost:8000/docs

## Starting Streamlit App
1. Start the streamlit app running `docker-compose up -d streamlit` in the root directory.
1. The streamlit app is now running on http://localhost:8501


# Web Scraper

The webscrape is a simple python script that uses requests and BeautifulSoup to scrape Well data from the OCD site. The data is then stored in an sqlite database located on `database/wells.db`.

You can run the webscraper by running `docker-compose up webscraper` in the root directory.

# Streamlit App/Dashboard

There are 3 functional pages in the streamlit app that can help explore the data in the database.

### Search Wells on Map

This will show all wells on a map. Thee is also the option of defining a search boundry by providing a list of lat/lon points that will create a polygon on the map. Only wells within that polygon will be shown once `Search Wells in Boundry` is clicked.

This is basically to visually demonstrate the solution for the second half of Part 2 of the take home assignment.

You can also download a list of the csv file containing the API numbers of the wells within the polygon. The result from the take home assignment is saved as `polygon_results.csv` in the root directory.

<img src="img/search_wells_1.png" alt="Search Wells on Map Screenshot 1" width="400"/>
<img src="img/search_wells_2.png" alt="Search Wells on Map Screenshot 2" width="400"/>
<img src="img/search_wells_3.png" alt="Search Wells on Map Screenshot 3" width="400"/>


### Get Well by ID

Well diplay details for a sincle well by entering the API number.

<img src="img/get_well_by_id.png" alt="Get Well by ID Screenshot" width="400"/>


### Browse All Wells
 
Navigate the list of all wells by API id.

<img src="img/browse_wells.png" alt="Browse All Wells Screenshot" width="400"/>