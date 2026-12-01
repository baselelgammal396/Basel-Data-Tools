import pandas as pd
import os
import re
from collections import defaultdict
import tkinter as tk
from tkinter import messagebox, filedialog, ttk, StringVar
try:
    from ttkbootstrap import Style
    TTKBOOTSTRAP_AVAILABLE = True
except ImportError:
    TTKBOOTSTRAP_AVAILABLE = False

# Area code database with state and cities
AREA_CODE_DATABASE = {
    '201': {'state': 'NJ', 'cities': ['Jersey City', 'Hackensack', 'Union City']},
    '202': {'state': 'DC', 'cities': ['Washington']},
    '203': {'state': 'CT', 'cities': ['Bridgeport', 'New Haven', 'Stamford']},
    '205': {'state': 'AL', 'cities': ['Birmingham', 'Tuscaloosa', 'Hoover']},
    '206': {'state': 'WA', 'cities': ['Seattle', 'Bainbridge Island']},
    '207': {'state': 'ME', 'cities': ['Portland', 'Lewiston', 'Bangor']},
    '208': {'state': 'ID', 'cities': ['Boise', 'Nampa', 'Meridian']},
    '209': {'state': 'CA', 'cities': ['Stockton', 'Modesto', 'Turlock']},
    '210': {'state': 'TX', 'cities': ['San Antonio']},
    '212': {'state': 'NY', 'cities': ['Manhattan', 'New York City']},
    '213': {'state': 'CA', 'cities': ['Los Angeles (Downtown)']},
    '214': {'state': 'TX', 'cities': ['Dallas']},
    '215': {'state': 'PA', 'cities': ['Philadelphia']},
    '216': {'state': 'OH', 'cities': ['Cleveland']},
    '217': {'state': 'IL', 'cities': ['Springfield', 'Champaign', 'Decatur']},
    '218': {'state': 'MN', 'cities': ['Duluth', 'Moorhead']},
    '219': {'state': 'IN', 'cities': ['Gary', 'Hammond', 'Munster']},
    '224': {'state': 'IL', 'cities': ['Elgin', 'Waukegan', 'Arlington Heights']},
    '225': {'state': 'LA', 'cities': ['Baton Rouge', 'Plaquemine']},
    '228': {'state': 'MS', 'cities': ['Gulfport', 'Biloxi', 'Pascagoula']},
    '229': {'state': 'GA', 'cities': ['Albany', 'Valdosta', 'Thomasville']},
    '231': {'state': 'MI', 'cities': ['Muskegon', 'Traverse City', 'Norton Shores']},
    '234': {'state': 'OH', 'cities': ['Akron', 'Canton', 'Youngstown']},
    '239': {'state': 'FL', 'cities': ['Fort Myers', 'Naples', 'Cape Coral']},
    '240': {'state': 'MD', 'cities': ['Germantown', 'Rockville', 'Gaithersburg']},
    '248': {'state': 'MI', 'cities': ['Troy', 'Southfield', 'Farmington Hills']},
    '251': {'state': 'AL', 'cities': ['Mobile', 'Daphne', 'Prichard']},
    '252': {'state': 'NC', 'cities': ['Greenville', 'Rocky Mount', 'Wilson']},
    '253': {'state': 'WA', 'cities': ['Tacoma', 'Kent', 'Federal Way']},
    '254': {'state': 'TX', 'cities': ['Waco', 'Killeen', 'Temple']},
    '256': {'state': 'AL', 'cities': ['Huntsville', 'Decatur', 'Florence']},
    '260': {'state': 'IN', 'cities': ['Fort Wayne', 'New Haven']},
    '262': {'state': 'WI', 'cities': ['Kenosha', 'Racine', 'Waukesha']},
    '267': {'state': 'PA', 'cities': ['Philadelphia']},
    '269': {'state': 'MI', 'cities': ['Kalamazoo', 'Battle Creek', 'Portage']},
    '270': {'state': 'KY', 'cities': ['Bowling Green', 'Owensboro', 'Paducah']},
    '276': {'state': 'VA', 'cities': ['Bristol', 'Martinsville', 'Wytheville']},
    '281': {'state': 'TX', 'cities': ['Houston (suburbs)', 'The Woodlands', 'Pasadena']},
    '301': {'state': 'MD', 'cities': ['Frederick', 'Gaithersburg', 'Rockville']},
    '302': {'state': 'DE', 'cities': ['Wilmington', 'Dover', 'Newark']},
    '303': {'state': 'CO', 'cities': ['Denver', 'Aurora', 'Lakewood']},
    '304': {'state': 'WV', 'cities': ['Charleston', 'Huntington', 'Morgantown']},
    '305': {'state': 'FL', 'cities': ['Miami', 'Key West', 'Hialeah']},
    '307': {'state': 'WY', 'cities': ['Cheyenne', 'Casper', 'Laramie']},
    '308': {'state': 'NE', 'cities': ['Grand Island', 'North Platte', 'Scottsbluff']},
    '309': {'state': 'IL', 'cities': ['Peoria', 'Bloomington', 'Normal']},
    '310': {'state': 'CA', 'cities': ['Santa Monica', 'Torrance', 'Beverly Hills']},
    '312': {'state': 'IL', 'cities': ['Chicago (Downtown)']},
    '313': {'state': 'MI', 'cities': ['Detroit', 'Dearborn', 'Livonia']},
    '314': {'state': 'MO', 'cities': ['St. Louis']},
    '315': {'state': 'NY', 'cities': ['Syracuse', 'Utica', 'Watertown']},
    '316': {'state': 'KS', 'cities': ['Wichita', 'Derby', 'Andover']},
    '317': {'state': 'IN', 'cities': ['Indianapolis', 'Carmel', 'Fishers']},
    '318': {'state': 'LA', 'cities': ['Shreveport', 'Monroe', 'Bossier City']},
    '319': {'state': 'IA', 'cities': ['Cedar Rapids', 'Waterloo', 'Iowa City']},
    '320': {'state': 'MN', 'cities': ['St. Cloud', 'Willmar']},
    '321': {'state': 'FL', 'cities': ['Orlando', 'Cocoa', 'Melbourne']},
    '323': {'state': 'CA', 'cities': ['Los Angeles (East)', 'Montebello']},
    '325': {'state': 'TX', 'cities': ['Abilene', 'San Angelo']},
    '330': {'state': 'OH', 'cities': ['Akron', 'Canton', 'Youngstown']},
    '331': {'state': 'IL', 'cities': ['Aurora', 'Naperville', 'Elgin']},
    '334': {'state': 'AL', 'cities': ['Montgomery', 'Auburn', 'Dothan']},
    '336': {'state': 'NC', 'cities': ['Greensboro', 'Winston-Salem', 'High Point']},
    '337': {'state': 'LA', 'cities': ['Lafayette', 'Lake Charles', 'New Iberia']},
    '339': {'state': 'MA', 'cities': ['Boston (suburbs)', 'Woburn', 'Malden']},
    '346': {'state': 'TX', 'cities': ['Houston']},
    '347': {'state': 'NY', 'cities': ['Brooklyn', 'Bronx', 'Queens']},
    '351': {'state': 'MA', 'cities': ['Boston (suburbs)', 'Lowell', 'Lawrence']},
    '352': {'state': 'FL', 'cities': ['Gainesville', 'Ocala', 'The Villages']},
    '360': {'state': 'WA', 'cities': ['Vancouver', 'Bellingham', 'Olympia']},
    '361': {'state': 'TX', 'cities': ['Corpus Christi', 'Victoria']},
    '385': {'state': 'UT', 'cities': ['Salt Lake City', 'Provo', 'West Valley City']},
    '386': {'state': 'FL', 'cities': ['Daytona Beach', 'Deltona', 'Palm Coast']},
    '401': {'state': 'RI', 'cities': ['Providence', 'Warwick', 'Cranston']},
    '402': {'state': 'NE', 'cities': ['Omaha', 'Lincoln']},
    '404': {'state': 'GA', 'cities': ['Atlanta']},
    '405': {'state': 'OK', 'cities': ['Oklahoma City', 'Norman', 'Edmond']},
    '406': {'state': 'MT', 'cities': ['Billings', 'Missoula', 'Great Falls']},
    '407': {'state': 'FL', 'cities': ['Orlando', 'Kissimmee', 'Sanford']},
    '408': {'state': 'CA', 'cities': ['San Jose', 'Sunnyvale', 'Santa Clara']},
    '409': {'state': 'TX', 'cities': ['Beaumont', 'Port Arthur', 'Galveston']},
    '410': {'state': 'MD', 'cities': ['Baltimore', 'Annapolis', 'Towson']},
    '412': {'state': 'PA', 'cities': ['Pittsburgh']},
    '413': {'state': 'MA', 'cities': ['Springfield', 'Chicopee', 'Pittsfield']},
    '414': {'state': 'WI', 'cities': ['Milwaukee', 'West Allis']},
    '415': {'state': 'CA', 'cities': ['San Francisco']},
    '417': {'state': 'MO', 'cities': ['Springfield', 'Joplin', 'Branson']},
    '419': {'state': 'OH', 'cities': ['Toledo', 'Findlay', 'Lima']},
    '423': {'state': 'TN', 'cities': ['Chattanooga', 'Johnson City', 'Kingsport']},
    '424': {'state': 'CA', 'cities': ['Los Angeles (West)', 'Santa Monica']},
    '425': {'state': 'WA', 'cities': ['Bellevue', 'Everett', 'Renton']},
    '430': {'state': 'TX', 'cities': ['Longview', 'Tyler']},
    '432': {'state': 'TX', 'cities': ['Midland', 'Odessa']},
    '434': {'state': 'VA', 'cities': ['Charlottesville', 'Lynchburg', 'Danville']},
    '435': {'state': 'UT', 'cities': ['St. George', 'Cedar City', 'Logan']},
    '440': {'state': 'OH', 'cities': ['Parma', 'Lorain', 'Elyria']},
    '442': {'state': 'CA', 'cities': ['Oceanside', 'Escondido', 'Vista']},
    '443': {'state': 'MD', 'cities': ['Baltimore']},
    '469': {'state': 'TX', 'cities': ['Dallas']},
    '470': {'state': 'GA', 'cities': ['Atlanta (suburbs)']},
    '475': {'state': 'CT', 'cities': ['Bridgeport', 'New Haven']},
    '478': {'state': 'GA', 'cities': ['Macon', 'Warner Robins']},
    '479': {'state': 'AR', 'cities': ['Fayetteville', 'Fort Smith', 'Rogers']},
    '480': {'state': 'AZ', 'cities': ['Mesa', 'Scottsdale', 'Tempe']},
    '484': {'state': 'PA', 'cities': ['Allentown', 'Reading']},
    '501': {'state': 'AR', 'cities': ['Little Rock', 'North Little Rock', 'Conway']},
    '502': {'state': 'KY', 'cities': ['Louisville', 'Jeffersontown']},
    '503': {'state': 'OR', 'cities': ['Portland', 'Salem', 'Gresham']},
    '504': {'state': 'LA', 'cities': ['New Orleans', 'Metairie', 'Kenner']},
    '505': {'state': 'NM', 'cities': ['Albuquerque', 'Santa Fe', 'Rio Rancho']},
    '507': {'state': 'MN', 'cities': ['Rochester', 'Mankato']},
    '508': {'state': 'MA', 'cities': ['Worcester', 'New Bedford', 'Brockton']},
    '509': {'state': 'WA', 'cities': ['Spokane', 'Yakima', 'Kennewick']},
    '510': {'state': 'CA', 'cities': ['Oakland', 'Fremont', 'Berkeley']},
    '512': {'state': 'TX', 'cities': ['Austin', 'Round Rock']},
    '513': {'state': 'OH', 'cities': ['Cincinnati', 'Hamilton']},
    '515': {'state': 'IA', 'cities': ['Des Moines', 'Ames', 'West Des Moines']},
    '516': {'state': 'NY', 'cities': ['Hempstead', 'Long Beach', 'Freeport']},
    '517': {'state': 'MI', 'cities': ['Lansing', 'East Lansing']},
    '518': {'state': 'NY', 'cities': ['Albany', 'Schenectady', 'Troy']},
    '520': {'state': 'AZ', 'cities': ['Tucson', 'Sierra Vista']},
    '530': {'state': 'CA', 'cities': ['Redding', 'Chico', 'Yuba City']},
    '540': {'state': 'VA', 'cities': ['Roanoke', 'Harrisonburg', 'Winchester']},
    '541': {'state': 'OR', 'cities': ['Eugene', 'Bend', 'Medford']},
    '551': {'state': 'NJ', 'cities': ['Jersey City', 'Hackensack']},
    '559': {'state': 'CA', 'cities': ['Fresno', 'Visalia', 'Clovis']},
    '561': {'state': 'FL', 'cities': ['West Palm Beach', 'Boca Raton', 'Boynton Beach']},
    '562': {'state': 'CA', 'cities': ['Long Beach', 'Lakewood', 'Whittier']},
    '563': {'state': 'IA', 'cities': ['Davenport', 'Dubuque', 'Clinton']},
    '567': {'state': 'OH', 'cities': ['Toledo', 'Lima']},
    '570': {'state': 'PA', 'cities': ['Scranton', 'Wilkes-Barre', 'Williamsport']},
    '571': {'state': 'VA', 'cities': ['Arlington', 'Alexandria', 'Fairfax']},
    '573': {'state': 'MO', 'cities': ['Columbia', 'Jefferson City', 'Cape Girardeau']},
    '574': {'state': 'IN', 'cities': ['South Bend', 'Elkhart', 'Mishawaka']},
    '575': {'state': 'NM', 'cities': ['Las Cruces', 'Roswell', 'Carlsbad']},
    '580': {'state': 'OK', 'cities': ['Lawton', 'Enid', 'Ponca City']},
    '585': {'state': 'NY', 'cities': ['Rochester', 'Greece', 'Irondequoit']},
    '586': {'state': 'MI', 'cities': ['Warren', 'Sterling Heights', 'St. Clair Shores']},
    '601': {'state': 'MS', 'cities': ['Jackson', 'Hattiesburg', 'Meridian']},
    '602': {'state': 'AZ', 'cities': ['Phoenix']},
    '603': {'state': 'NH', 'cities': ['Manchester', 'Nashua', 'Concord']},
    '605': {'state': 'SD', 'cities': ['Sioux Falls', 'Rapid City', 'Aberdeen']},
    '606': {'state': 'KY', 'cities': ['Ashland', 'Winchester']},
    '607': {'state': 'NY', 'cities': ['Binghamton', 'Ithaca', 'Elmira']},
    '608': {'state': 'WI', 'cities': ['Madison', 'Janesville', 'La Crosse']},
    '609': {'state': 'NJ', 'cities': ['Trenton', 'Atlantic City', 'Princeton']},
    '610': {'state': 'PA', 'cities': ['Allentown', 'Reading', 'Chester']},
    '612': {'state': 'MN', 'cities': ['Minneapolis']},
    '614': {'state': 'OH', 'cities': ['Columbus']},
    '615': {'state': 'TN', 'cities': ['Nashville', 'Murfreesboro', 'Franklin']},
    '616': {'state': 'MI', 'cities': ['Grand Rapids', 'Wyoming', 'Kentwood']},
    '617': {'state': 'MA', 'cities': ['Boston', 'Cambridge', 'Somerville']},
    '618': {'state': 'IL', 'cities': ['East St. Louis', 'Carbondale', 'Belleville']},
    '619': {'state': 'CA', 'cities': ['San Diego']},
    '620': {'state': 'KS', 'cities': ['Hutchinson', 'Dodge City', 'Garden City']},
    '623': {'state': 'AZ', 'cities': ['Glendale', 'Peoria', 'Sun City']},
    '626': {'state': 'CA', 'cities': ['Pasadena', 'Arcadia', 'West Covina']},
    '629': {'state': 'TN', 'cities': ['Nashville']},
    '630': {'state': 'IL', 'cities': ['Aurora', 'Naperville', 'Wheaton']},
    '631': {'state': 'NY', 'cities': ['Brentwood', 'West Babylon', 'Huntington']},
    '636': {'state': 'MO', 'cities': ["O'Fallon", 'St. Charles', 'Wentzville']},
    '641': {'state': 'IA', 'cities': ['Mason City', 'Ottumwa', 'Marshalltown']},
    '646': {'state': 'NY', 'cities': ['Manhattan', 'New York City']},
    '650': {'state': 'CA', 'cities': ['San Mateo', 'Redwood City', 'Palo Alto']},
    '651': {'state': 'MN', 'cities': ['St. Paul', 'Woodbury', 'Eagan']},
    '657': {'state': 'CA', 'cities': ['Anaheim', 'Santa Ana', 'Irvine']},
    '660': {'state': 'MO', 'cities': ['Sedalia', 'Warrensburg', 'Kirksville']},
    '661': {'state': 'CA', 'cities': ['Bakersfield', 'Lancaster', 'Palmdale']},
    '662': {'state': 'MS', 'cities': ['Tupelo', 'Southaven', 'Greenville']},
    '667': {'state': 'MD', 'cities': ['Baltimore']},
    '669': {'state': 'CA', 'cities': ['San Jose', 'Sunnyvale']},
    '678': {'state': 'GA', 'cities': ['Atlanta (suburbs)', 'Marietta', 'Alpharetta']},
    '681': {'state': 'WV', 'cities': ['Charleston', 'Huntington']},
    '682': {'state': 'TX', 'cities': ['Fort Worth', 'Arlington']},
    '701': {'state': 'ND', 'cities': ['Fargo', 'Bismarck', 'Grand Forks']},
    '702': {'state': 'NV', 'cities': ['Las Vegas', 'Henderson', 'North Las Vegas']},
    '703': {'state': 'VA', 'cities': ['Arlington', 'Alexandria', 'Reston']},
    '704': {'state': 'NC', 'cities': ['Charlotte', 'Concord', 'Gastonia']},
    '706': {'state': 'GA', 'cities': ['Augusta', 'Columbus', 'Athens']},
    '707': {'state': 'CA', 'cities': ['Santa Rosa', 'Vallejo', 'Fairfield']},
    '708': {'state': 'IL', 'cities': ['Cicero', 'Oak Lawn', 'Berwyn']},
    '712': {'state': 'IA', 'cities': ['Sioux City', 'Council Bluffs']},
    '713': {'state': 'TX', 'cities': ['Houston']},
    '714': {'state': 'CA', 'cities': ['Anaheim', 'Huntington Beach', 'Garden Grove']},
    '715': {'state': 'WI', 'cities': ['Eau Claire', 'Wausau', 'Stevens Point']},
    '716': {'state': 'NY', 'cities': ['Buffalo', 'Niagara Falls', 'Cheektowaga']},
    '717': {'state': 'PA', 'cities': ['Harrisburg', 'York', 'Lancaster']},
    '718': {'state': 'NY', 'cities': ['Brooklyn', 'Queens', 'Bronx']},
    '719': {'state': 'CO', 'cities': ['Colorado Springs', 'Pueblo']},
    '720': {'state': 'CO', 'cities': ['Denver', 'Aurora']},
    '724': {'state': 'PA', 'cities': ['New Castle', 'Greensburg', 'Washington']},
    '725': {'state': 'NV', 'cities': ['Las Vegas', 'Henderson']},
    '727': {'state': 'FL', 'cities': ['St. Petersburg', 'Clearwater', 'Largo']},
    '731': {'state': 'TN', 'cities': ['Jackson', 'Dyersburg', 'Martin']},
    '732': {'state': 'NJ', 'cities': ['Toms River', 'New Brunswick', 'Lakewood']},
    '734': {'state': 'MI', 'cities': ['Ann Arbor', 'Livonia', 'Westland']},
    '737': {'state': 'TX', 'cities': ['Austin']},
    '740': {'state': 'OH', 'cities': ['Newark', 'Lancaster', 'Zanesville']},
    '747': {'state': 'CA', 'cities': ['Burbank', 'Glendale', 'Van Nuys']},
    '754': {'state': 'FL', 'cities': ['Fort Lauderdale', 'Hollywood', 'Pembroke Pines']},
    '757': {'state': 'VA', 'cities': ['Virginia Beach', 'Norfolk', 'Chesapeake']},
    '760': {'state': 'CA', 'cities': ['Oceanside', 'Carlsbad', 'Vista']},
    '762': {'state': 'GA', 'cities': ['Augusta', 'Columbus']},
    '763': {'state': 'MN', 'cities': ['Brooklyn Park', 'Maple Grove', 'Plymouth']},
    '765': {'state': 'IN', 'cities': ['Muncie', 'Lafayette', 'Kokomo']},
    '769': {'state': 'MS', 'cities': ['Jackson']},
    '770': {'state': 'GA', 'cities': ['Marietta', 'Smyrna', 'Roswell']},
    '772': {'state': 'FL', 'cities': ['Port St. Lucie', 'Vero Beach']},
    '773': {'state': 'IL', 'cities': ['Chicago']},
    '774': {'state': 'MA', 'cities': ['Worcester', 'New Bedford']},
    '775': {'state': 'NV', 'cities': ['Reno', 'Carson City', 'Elko']},
    '779': {'state': 'IL', 'cities': ['Rockford', 'Joliet']},
    '781': {'state': 'MA', 'cities': ['Boston (suburbs)', 'Lynn', 'Quincy']},
    '785': {'state': 'KS', 'cities': ['Topeka', 'Lawrence', 'Manhattan']},
    '786': {'state': 'FL', 'cities': ['Miami']},
    '801': {'state': 'UT', 'cities': ['Salt Lake City', 'West Valley City', 'Provo']},
    '802': {'state': 'VT', 'cities': ['Burlington', 'Rutland', 'Montpelier']},
    '803': {'state': 'SC', 'cities': ['Columbia', 'Rock Hill', 'Sumter']},
    '804': {'state': 'VA', 'cities': ['Richmond', 'Petersburg', 'Hopewell']},
    '805': {'state': 'CA', 'cities': ['Oxnard', 'Thousand Oaks', 'Santa Barbara']},
    '806': {'state': 'TX', 'cities': ['Lubbock', 'Amarillo']},
    '808': {'state': 'HI', 'cities': ['Honolulu', 'Pearl City', 'Hilo']},
    '810': {'state': 'MI', 'cities': ['Flint', 'Port Huron', 'Burton']},
    '812': {'state': 'IN', 'cities': ['Evansville', 'Bloomington', 'Terre Haute']},
    '813': {'state': 'FL', 'cities': ['Tampa', 'Brandon', 'Riverview']},
    '814': {'state': 'PA', 'cities': ['Erie', 'Altoona', 'State College']},
    '815': {'state': 'IL', 'cities': ['Rockford', 'Joliet', 'Romeoville']},
    '816': {'state': 'MO', 'cities': ['Kansas City', 'Independence', 'Blue Springs']},
    '817': {'state': 'TX', 'cities': ['Fort Worth', 'Arlington', 'Grand Prairie']},
    '818': {'state': 'CA', 'cities': ['Burbank', 'Glendale', 'North Hollywood']},
    '828': {'state': 'NC', 'cities': ['Asheville', 'Hickory', 'Morganton']},
    '830': {'state': 'TX', 'cities': ['New Braunfels', 'Del Rio', 'Uvalde']},
    '831': {'state': 'CA', 'cities': ['Salinas', 'Santa Cruz', 'Monterey']},
    '832': {'state': 'TX', 'cities': ['Houston']},
    '843': {'state': 'SC', 'cities': ['Charleston', 'Myrtle Beach', 'Hilton Head']},
    '845': {'state': 'NY', 'cities': ['Poughkeepsie', 'Newburgh', 'Middletown']},
    '847': {'state': 'IL', 'cities': ['Schaumburg', 'Evanston', 'Palatine']},
    '848': {'state': 'NJ', 'cities': ['New Brunswick', 'Perth Amboy']},
    '850': {'state': 'FL', 'cities': ['Tallahassee', 'Pensacola', 'Panama City']},
    '856': {'state': 'NJ', 'cities': ['Cherry Hill', 'Camden', 'Vineland']},
    '857': {'state': 'MA', 'cities': ['Boston']},
    '858': {'state': 'CA', 'cities': ['San Diego (North)']},
    '859': {'state': 'KY', 'cities': ['Lexington', 'Covington', 'Richmond']},
    '860': {'state': 'CT', 'cities': ['Hartford', 'Waterbury', 'New Britain']},
    '862': {'state': 'NJ', 'cities': ['Newark', 'Paterson']},
    '863': {'state': 'FL', 'cities': ['Lakeland', 'Winter Haven', 'Sebring']},
    '864': {'state': 'SC', 'cities': ['Greenville', 'Spartanburg', 'Anderson']},
    '865': {'state': 'TN', 'cities': ['Knoxville', 'Oak Ridge']},
    '870': {'state': 'AR', 'cities': ['Jonesboro', 'Pine Bluff', 'Texarkana']},
    '872': {'state': 'IL', 'cities': ['Chicago']},
    '878': {'state': 'PA', 'cities': ['Pittsburgh']},
    '901': {'state': 'TN', 'cities': ['Memphis', 'Germantown', 'Bartlett']},
    '903': {'state': 'TX', 'cities': ['Tyler', 'Longview', 'Texarkana']},
    '904': {'state': 'FL', 'cities': ['Jacksonville', 'St. Augustine']},
    '906': {'state': 'MI', 'cities': ['Marquette', 'Sault Ste. Marie']},
    '907': {'state': 'AK', 'cities': ['Anchorage', 'Fairbanks', 'Juneau']},
    '908': {'state': 'NJ', 'cities': ['Elizabeth', 'Union', 'Plainfield']},
    '909': {'state': 'CA', 'cities': ['San Bernardino', 'Riverside', 'Rancho Cucamonga']},
    '910': {'state': 'NC', 'cities': ['Fayetteville', 'Wilmington', 'Jacksonville']},
    '912': {'state': 'GA', 'cities': ['Savannah', 'Hinesville', 'Statesboro']},
    '913': {'state': 'KS', 'cities': ['Overland Park', 'Kansas City', 'Olathe']},
    '914': {'state': 'NY', 'cities': ['Yonkers', 'New Rochelle', 'Mount Vernon']},
    '915': {'state': 'TX', 'cities': ['El Paso']},
    '916': {'state': 'CA', 'cities': ['Sacramento', 'Elk Grove', 'Roseville']},
    '917': {'state': 'NY', 'cities': ['New York City (Mobile)']},
    '918': {'state': 'OK', 'cities': ['Tulsa', 'Broken Arrow', 'Muskogee']},
    '919': {'state': 'NC', 'cities': ['Raleigh', 'Durham', 'Cary']},
    '920': {'state': 'WI', 'cities': ['Green Bay', 'Appleton', 'Oshkosh']},
    '925': {'state': 'CA', 'cities': ['Concord', 'Antioch', 'Walnut Creek']},
    '928': {'state': 'AZ', 'cities': ['Yuma', 'Flagstaff', 'Lake Havasu City']},
    '929': {'state': 'NY', 'cities': ['Brooklyn', 'Queens']},
    '931': {'state': 'TN', 'cities': ['Clarksville', 'Cookeville', 'Columbia']},
    '936': {'state': 'TX', 'cities': ['Conroe', 'Huntsville', 'Lufkin']},
    '937': {'state': 'OH', 'cities': ['Dayton', 'Springfield', 'Kettering']},
    '940': {'state': 'TX', 'cities': ['Denton', 'Wichita Falls', 'Lewisville']},
    '941': {'state': 'FL', 'cities': ['Sarasota', 'Bradenton', 'North Port']},
    '947': {'state': 'MI', 'cities': ['Troy', 'Pontiac']},
    '949': {'state': 'CA', 'cities': ['Irvine', 'Mission Viejo', 'Newport Beach']},
    '951': {'state': 'CA', 'cities': ['Riverside', 'Corona', 'Murrieta']},
    '952': {'state': 'MN', 'cities': ['Bloomington', 'Eden Prairie', 'Minnetonka']},
    '954': {'state': 'FL', 'cities': ['Fort Lauderdale', 'Pembroke Pines', 'Hollywood']},
    '956': {'state': 'TX', 'cities': ['Laredo', 'McAllen', 'Brownsville']},
    '970': {'state': 'CO', 'cities': ['Fort Collins', 'Greeley', 'Grand Junction']},
    '971': {'state': 'OR', 'cities': ['Portland', 'Salem']},
    '972': {'state': 'TX', 'cities': ['Dallas (suburbs)', 'Irving', 'Plano']},
    '973': {'state': 'NJ', 'cities': ['Newark', 'Paterson', 'East Orange']},
    '978': {'state': 'MA', 'cities': ['Lowell', 'Lawrence', 'Fitchburg']},
    '979': {'state': 'TX', 'cities': ['College Station', 'Bryan', 'Lake Jackson']},
    '980': {'state': 'NC', 'cities': ['Charlotte']},
    '984': {'state': 'NC', 'cities': ['Raleigh', 'Durham']},
    '985': {'state': 'LA', 'cities': ['Houma', 'Slidell', 'Hammond']},
    '989': {'state': 'MI', 'cities': ['Saginaw', 'Midland', 'Bay City']},
}

def find_matching_column(col_name):
    """Find which standard column a header should map to based on patterns."""
    col_name_lower = col_name.lower()
    
    if re.search(r'phone|\bph\b|mobile|landline|cell', col_name_lower):
        return 'Phone'
    
    return None

def find_phone_columns(df, max_columns=2):
    """Find phone columns."""
    phone_cols = []
    potential_cols = []
    
    for col in df.columns:
        col_lower = col.lower()
        allowed_keywords = ["phone", "mobile", "landline", "cell", "cellular"]
        if not any(keyword in col_lower for keyword in allowed_keywords):
            continue
        skip_keywords = ['date', 'time', 'status', 'result', 'disposition', 'report', 'activity']
        if any(keyword in col_lower for keyword in skip_keywords):
            continue
        potential_cols.append(col)
    
    for col in potential_cols:
        sample_values = df[col].dropna().head(50)
        if len(sample_values) == 0:
            continue
        valid_count = 0
        for val in sample_values:
            phone_str = str(val)
            phone_digits = re.sub(r'[^0-9]', '', phone_str)
            if len(phone_digits) >= 10:
                valid_count += 1
        validity_rate = valid_count / len(sample_values) if len(sample_values) > 0 else 0
        if validity_rate >= 0.02:
            phone_cols.append(col)
            if len(phone_cols) == max_columns:
                break
    return phone_cols

class AreaCodeApp(tk.Tk):
    def __init__(self):
        super().__init__()
        
        if TTKBOOTSTRAP_AVAILABLE:
            self.style = Style(theme='flatly')
        
        self.title("Basel - Area Code Analysis")
        self.geometry("1100x700")
        self.resizable(True, True)
        
        # Header
        header_frame = ttk.Frame(self, padding=15)
        header_frame.pack(fill="x")
        
        ttk.Label(header_frame, text="Area Code Analysis", font=("Helvetica", 18, "bold")).pack(anchor="w")
        ttk.Label(header_frame, text="Analyze phone number area codes with built-in state and city database", 
                 font=("Helvetica", 10)).pack(anchor="w", pady=(5,0))
        
        # Control frame
        control_frame = ttk.Frame(self, padding=(15,10))
        control_frame.pack(fill="x")
        
        ttk.Button(control_frame, text="📁 Select File", command=self.select_file, width=15).pack(side="left", padx=5)
        ttk.Button(control_frame, text="💾 Export Results", command=self.export_results, width=15).pack(side="left", padx=5)
        ttk.Button(control_frame, text="📋 Copy Selected", command=self.copy_selected, width=15).pack(side="left", padx=5)
        ttk.Button(control_frame, text="🔄 Clear", command=self.clear_results, width=12).pack(side="left", padx=5)
        
        self.status_var = StringVar(value="Ready - Select a file to analyze")
        ttk.Label(control_frame, textvariable=self.status_var, foreground="blue").pack(side="left", padx=15)
        
        # Main content
        paned = ttk.PanedWindow(self, orient="horizontal")
        paned.pack(fill="both", expand=True, padx=15, pady=10)
        
        # Left pane - Results table
        left_frame = ttk.LabelFrame(paned, text="Area Code Results", padding=10)
        paned.add(left_frame, weight=3)
        
        tree_frame = ttk.Frame(left_frame)
        tree_frame.pack(fill="both", expand=True)
        
        tree_scroll_y = ttk.Scrollbar(tree_frame, orient="vertical")
        tree_scroll_x = ttk.Scrollbar(tree_frame, orient="horizontal")
        
        self.tree = ttk.Treeview(tree_frame, 
                                 columns=("area_code", "state", "count", "cities"),
                                 show="headings",
                                 yscrollcommand=tree_scroll_y.set,
                                 xscrollcommand=tree_scroll_x.set,
                                 selectmode="extended")
        
        tree_scroll_y.config(command=self.tree.yview)
        tree_scroll_x.config(command=self.tree.xview)
        
        self.tree.heading("area_code", text="Area Code", command=lambda: self.sort_column("area_code", False))
        self.tree.heading("state", text="State", command=lambda: self.sort_column("state", False))
        self.tree.heading("count", text="Lead Count", command=lambda: self.sort_column("count", False))
        self.tree.heading("cities", text="Cities", command=lambda: self.sort_column("cities", False))
        
        self.tree.column("area_code", width=100, anchor="center")
        self.tree.column("state", width=80, anchor="center")
        self.tree.column("count", width=120, anchor="center")
        self.tree.column("cities", width=400, anchor="w")
        
        self.tree.grid(row=0, column=0, sticky="nsew")
        tree_scroll_y.grid(row=0, column=1, sticky="ns")
        tree_scroll_x.grid(row=1, column=0, sticky="ew")
        
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)
        
        # Right pane - Summary
        right_frame = ttk.LabelFrame(paned, text="Summary", padding=10)
        paned.add(right_frame, weight=1)
        
        self.summary_text = tk.Text(right_frame, width=30, height=20, font=("Courier", 10), wrap="word")
        summary_scroll = ttk.Scrollbar(right_frame, orient="vertical", command=self.summary_text.yview)
        self.summary_text.configure(yscrollcommand=summary_scroll.set)
        
        self.summary_text.pack(side="left", fill="both", expand=True)
        summary_scroll.pack(side="right", fill="y")
        
        # Footer
        footer = ttk.Label(self, text="© 2025 Basel Hassan", 
                          font=("Helvetica", 8), foreground="gray")
        footer.pack(pady=(5,10))
        
        self.current_data = []
        self.file_name = None
    
    def sort_column(self, col, reverse):
        """Sort treeview by column"""
        data_list = [(self.tree.set(item, col), item) for item in self.tree.get_children('')]
        
        if col == "count":
            data_list.sort(key=lambda x: int(x[0].replace(',', '')), reverse=reverse)
        else:
            data_list.sort(reverse=reverse)
        
        for index, (val, item) in enumerate(data_list):
            self.tree.move(item, '', index)
        
        self.tree.heading(col, command=lambda: self.sort_column(col, not reverse))
    
    def select_file(self):
        input_file = filedialog.askopenfilename(
            title="Select CSV or Excel file",
            filetypes=[("CSV and Excel files", "*.csv *.xlsx *.xls"), 
                      ("CSV files", "*.csv"), ("Excel files", "*.xlsx *.xls"), 
                      ("All files", "*.*")]
        )
        if not input_file:
            return
        
        self.analyze_file(input_file)
    
    def analyze_file(self, input_file):
        try:
            self.status_var.set("Reading file...")
            self.update_idletasks()
            
            # Read file
            file_extension = os.path.splitext(input_file)[1].lower()
            self.file_name = os.path.splitext(os.path.basename(input_file))[0]
            
            if file_extension in ['.xlsx', '.xls']:
                df = pd.read_excel(input_file, dtype=str)
            else:
                try:
                    df = pd.read_csv(input_file, dtype=str, encoding='utf-8')
                except UnicodeDecodeError:
                    try:
                        df = pd.read_csv(input_file, dtype=str, encoding='latin-1')
                    except UnicodeDecodeError:
                        df = pd.read_csv(input_file, dtype=str, encoding='cp1252')
            
            # Find phone columns
            self.status_var.set("Finding phone columns...")
            self.update_idletasks()
            
            phone_cols = find_phone_columns(df)
            
            if not phone_cols:
                messagebox.showerror("Error", "No phone columns found in the file!")
                self.status_var.set("Ready - Select a file to analyze")
                return
            
            # Extract area codes
            self.status_var.set("Analyzing area codes...")
            self.update_idletasks()
            
            area_code_counts = defaultdict(int)
            total_records = 0
            
            for phone_col in phone_cols:
                for idx, row in df.iterrows():
                    phone = str(row[phone_col]) if pd.notna(row[phone_col]) else ""
                    phone_digits = ''.join(filter(str.isdigit, phone))
                    
                    if len(phone_digits) >= 3:
                        area_code = phone_digits[:3]
                        area_code_counts[area_code] += 1
                        total_records += 1
            
            # Prepare results using database
            self.current_data = []
            for area_code, count in area_code_counts.items():
                db_info = AREA_CODE_DATABASE.get(area_code, {'state': 'Unknown', 'cities': []})
                state = db_info['state']
                cities = ', '.join(db_info['cities'][:3])  # Show top 3 cities
                if len(db_info['cities']) > 3:
                    cities += f" (+{len(db_info['cities']) - 3} more)"
                
                self.current_data.append({
                    'area_code': area_code,
                    'state': state,
                    'count': count,
                    'cities': cities if cities else 'N/A'
                })
            
            # Sort by count descending
            self.current_data.sort(key=lambda x: x['count'], reverse=True)
            
            # Display results
            self.display_results(total_records)
            
            self.status_var.set(f"Analysis complete - {len(self.current_data)} area codes found")
            
        except Exception as e:
            import traceback
            messagebox.showerror("Error", f"Error analyzing file:\n{str(e)}\n\n{traceback.format_exc()}")
            self.status_var.set("Ready - Select a file to analyze")
    
    def display_results(self, total_records):
        """Display results in treeview and summary"""
        # Clear existing data
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Populate treeview
        for data in self.current_data:
            self.tree.insert("", "end", values=(
                data['area_code'],
                data['state'],
                f"{data['count']:,}",
                data['cities']
            ))
        
        # Update summary
        self.summary_text.config(state="normal")
        self.summary_text.delete("1.0", tk.END)
        
        summary = f"ANALYSIS SUMMARY\n"
        summary += f"{'='*40}\n\n"
        summary += f"File: {self.file_name}\n"
        summary += f"Total Records: {total_records:,}\n"
        summary += f"Unique Area Codes: {len(self.current_data)}\n\n"
        
        summary += f"TOP 10 AREA CODES\n"
        summary += f"{'-'*40}\n"
        for idx, data in enumerate(self.current_data[:10], 1):
            pct = (data['count'] / total_records * 100) if total_records > 0 else 0
            summary += f"{idx}. {data['area_code']} ({data['state']})\n"
            summary += f"   Leads: {data['count']:,} ({pct:.2f}%)\n"
            if data['cities'] != 'N/A':
                summary += f"   {data['cities']}\n"
            summary += "\n"
        
        # State summary
        state_totals = defaultdict(int)
        for data in self.current_data:
            state_totals[data['state']] += data['count']
        
        sorted_states = sorted(state_totals.items(), key=lambda x: x[1], reverse=True)
        
        summary += f"\nTOP 10 STATES (by Lead Count)\n"
        summary += f"{'-'*40}\n"
        for idx, (state, count) in enumerate(sorted_states[:10], 1):
            pct = (count / total_records * 100) if total_records > 0 else 0
            summary += f"{idx}. {state}: {count:,} ({pct:.2f}%)\n"
        
        self.summary_text.insert("1.0", summary)
        self.summary_text.config(state="disabled")
    
    def copy_selected(self):
        """Copy selected rows to clipboard"""
        selected_items = self.tree.selection()
        if not selected_items:
            messagebox.showinfo("No Selection", "Please select rows to copy")
            return
        
        data_lines = []
        for item in selected_items:
            values = self.tree.item(item)['values']
            line = f"{values[0]}\t{values[1]}\t{values[2]}\t{values[3]}"
            data_lines.append(line)
        
        clipboard_data = "\n".join(data_lines)
        
        self.clipboard_clear()
        self.clipboard_append(clipboard_data)
        
        messagebox.showinfo("Copied", f"Copied {len(selected_items)} row(s) to clipboard!")
    
    def export_results(self):
        """Export results to CSV files - user chooses location"""
        if not self.current_data:
            messagebox.showinfo("No Data", "No data to export. Please analyze a file first.")
            return
        
        try:
            from datetime import datetime
            
            # Base filename
            base_name = self.file_name if self.file_name else "AreaCodeAnalysis"
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Ask user where to save the Results file
            results_file = filedialog.asksaveasfilename(
                title="Save Results File",
                defaultextension=".csv",
                filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
                initialfile=f"{base_name}_Results_{timestamp}.csv"
            )
            
            if not results_file:
                return  # User cancelled
            
            # Export Results CSV (with correct column order)
            results_df = pd.DataFrame(self.current_data)
            # Reorder columns: Area Code, Lead Count, State, Cities
            results_df = results_df[['area_code', 'count', 'state', 'cities']]
            results_df.columns = ['Area Code', 'Lead Count', 'State', 'Cities']
            results_df.to_csv(results_file, index=False)
            
            # Ask user where to save the Summary file
            results_dir = os.path.dirname(results_file)
            summary_file = filedialog.asksaveasfilename(
                title="Save Summary File",
                defaultextension=".csv",
                filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
                initialfile=f"{base_name}_Summary_{timestamp}.csv",
                initialdir=results_dir
            )
            
            if not summary_file:
                # User cancelled summary, but results already saved
                messagebox.showinfo("Partial Export", 
                                  f"Results file saved successfully!\n\n"
                                  f"{results_file}\n\n"
                                  f"Summary export was cancelled.")
                return
            
            # Calculate summary data
            total_records = sum(data['count'] for data in self.current_data)
            
            # Top 10 Area Codes
            top_area_codes = self.current_data[:10]
            area_code_summary = []
            for idx, data in enumerate(top_area_codes, 1):
                pct = (data['count'] / total_records * 100) if total_records > 0 else 0
                area_code_summary.append({
                    'Rank': idx,
                    'Area Code': data['area_code'],
                    'State': data['state'],
                    'Lead Count': data['count'],
                    'Percentage': f"{pct:.2f}%",
                    'Cities': data['cities']
                })
            
            # State totals
            state_totals = defaultdict(int)
            for data in self.current_data:
                state_totals[data['state']] += data['count']
            
            sorted_states = sorted(state_totals.items(), key=lambda x: x[1], reverse=True)[:10]
            state_summary = []
            for idx, (state, count) in enumerate(sorted_states, 1):
                pct = (count / total_records * 100) if total_records > 0 else 0
                state_summary.append({
                    'Rank': idx,
                    'State': state,
                    'Total Leads': count,
                    'Percentage': f"{pct:.2f}%"
                })
            
            # Write summary file with multiple sections
            with open(summary_file, 'w', newline='') as f:
                f.write(f"AREA CODE ANALYSIS SUMMARY\n")
                f.write(f"File: {self.file_name}\n")
                f.write(f"Total Records: {total_records:,}\n")
                f.write(f"Unique Area Codes: {len(self.current_data)}\n")
                f.write(f"Analysis Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                
                f.write("TOP 10 AREA CODES\n")
                pd.DataFrame(area_code_summary).to_csv(f, index=False)
                
                f.write("\n\nTOP 10 STATES BY LEAD COUNT\n")
                pd.DataFrame(state_summary).to_csv(f, index=False)
            
            messagebox.showinfo("Export Successful", 
                              f"Files exported successfully!\n\n"
                              f"Results:\n{results_file}\n\n"
                              f"Summary:\n{summary_file}")
            
        except Exception as e:
            import traceback
            messagebox.showerror("Export Error", f"Error exporting results:\n{str(e)}\n\n{traceback.format_exc()}")
    
    def clear_results(self):
        """Clear all results"""
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        self.summary_text.config(state="normal")
        self.summary_text.delete("1.0", tk.END)
        self.summary_text.config(state="disabled")
        
        self.current_data = []
        self.file_name = None
        self.status_var.set("Ready - Select a file to analyze")

if __name__ == "__main__":
    app = AreaCodeApp()
    app.mainloop()