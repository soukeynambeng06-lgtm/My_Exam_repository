import os
import sqlite3
import streamlit as st
import pandas as pd
from requests import get                 
from bs4 import BeautifulSoup as bs    

KOBO_URL = 'https://ee.kobotoolbox.org/x/qWuVShhT'
GOOGLE_FORM_URL = 'https://forms.gle/RKzXju7GWWJKN6FVA'

st.markdown("<h1 style='text-align: center; color: black;'>MY DATA APP</h1>", unsafe_allow_html=True)

st.markdown("""
Cette application permet de scraper, télécharger et visualiser des données sur les livres, les voitures, les motos et la météo.
* **Python libraries:** pandas, streamlit, requests, bs4, sqlite3
* **Data source:** [Books to Scrape](https://books.toscrape.com/), [Gaaraas](https://www.gaaraas.com/), [Dakar-Auto](https://dakar-auto.com/), bulletins météo ANACIM.
""")


st.markdown('''<style> .stButton>button {
    font-size: 12px;
    height: 3em;
    width: 25em;
}</style>''', unsafe_allow_html=True)


# Fonction de scraping : Books to Scrape, plusieurs pages 
def scrape_books(nb_pages):
    df = pd.DataFrame()
    for index_page in range(1, nb_pages + 1):
        url = f'https://books.toscrape.com/catalogue/page-{index_page}.html'
        page_source = get(url)
        soup_page = bs(page_source.content, 'html.parser')
        containers = soup_page.find_all('li', 'col-xs-6 col-sm-4 col-md-3 col-lg-3')
        data = []
        for container in containers:
            try:
                dic = {
                    'titre': container.h3.a['title'],
                    'prix': container.find('p', 'price_color').text,
                    'disponibilite': container.find('p', 'instock availability').text.strip(),
                    'note': container.find('p', 'star-rating')['class'][1]
                }
                data.append(dic)
            except:
                pass
        DF = pd.DataFrame(data)
        df = pd.concat([df, DF], axis = 0).reset_index(drop = True)
    return df



def load_(dataframe, title, key) :
    st.markdown("""
    <style>
    div.stButton {text-align:center}
    </style>""", unsafe_allow_html=True)

    if st.button(title, key):
        st.subheader('Display data dimension')
        st.write('Data dimension: ' + str(dataframe.shape[0]) + ' rows and ' + str(dataframe.shape[1]) + ' columns.')
        st.dataframe(dataframe)



menu = st.sidebar.selectbox('Menu', ['Scraper des données', 'Télécharger les données brutes',
                                     'Dashboard des données nettoyées', "Évaluer l'application"])

# 1. Scraper des données sur plusieurs pages
if menu == 'Scraper des données':
    st.subheader('Scraper Books to Scrape sur plusieurs pages')
    nb_pages = st.number_input('Nombre de pages à scraper (1 à 50)', min_value = 1, max_value = 50, value = 3)
    if st.button('Scraper', key = 'scraper'):
        df = scrape_books(nb_pages)
        st.write('Data dimension: ' + str(df.shape[0]) + ' rows and ' + str(df.shape[1]) + ' columns.')
        st.dataframe(df)

# 2. Télécharger les données brutes (Web Scraper, non nettoyées)
elif menu == 'Télécharger les données brutes':
    st.subheader('Données brutes issues de Web Scraper (non nettoyées)')
    fichiers = {'Books to Scrape': 'data/books_toscrape.xlsx',
                'Gaaraas': 'data/gaaraas.xlsx',
                'Dakar-Auto motos et scooters': 'data/dakar_auto_motos.xlsx'}
    for i, (nom, chemin) in enumerate(fichiers.items()):
        if os.path.exists(chemin):
            df = pd.read_excel(chemin)
            load_(df, nom, str(i))
            st.download_button('Télécharger ' + nom + ' (csv)', df.to_csv(index = False).encode('utf-8'),
                               file_name = os.path.basename(chemin).replace('.xlsx', '.csv'), mime = 'text/csv', key = 'dl' + str(i))
        else:
            st.warning('Fichier introuvable : ' + chemin)

# 3. Dashboard des données nettoyées (Selenium, stockées dans la base SQL)
elif menu == 'Dashboard des données nettoyées':
    st.subheader('Dashboard des données nettoyées (Selenium)')
    source = st.selectbox('Source de données', ['Books to Scrape', 'Gaaraas', 'Dakar-Auto motos et scooters', 'Bulletins météo'])
    tables = {'Books to Scrape': 'Books_table', 'Gaaraas': 'Gaaraas_table',
              'Dakar-Auto motos et scooters': 'Motos_table', 'Bulletins météo': 'Meteo_table'}

    # lire la table avec read_sql_query
    conn = sqlite3.connect('data/Projet.db')
    df = pd.read_sql_query('SELECT * FROM ' + tables[source], conn)
    conn.close()

    st.write('Data dimension: ' + str(df.shape[0]) + ' rows and ' + str(df.shape[1]) + ' columns.')
    st.dataframe(df)

    if source == 'Books to Scrape':
        st.write('Nombre de livres par note')
        st.bar_chart(df['note'].value_counts().sort_index())
        st.write('Prix moyen par catégorie (10 plus chères)')
        st.bar_chart(df.groupby('categorie')['prix'].mean().sort_values(ascending = False).head(10))
    elif source == 'Gaaraas':
        st.write('Nombre d\'annonces par marque (10 premières)')
        st.bar_chart(df['marque'].value_counts().head(10))
        st.write('Prix moyen par année')
        st.bar_chart(df.groupby('annee')['prix'].mean())
    elif source == 'Dakar-Auto motos et scooters':
        st.write('Nombre d\'annonces par localisation (10 premières)')
        st.bar_chart(df['localisation'].value_counts().head(10))
        st.write('Prix moyen par type (10 plus chers)')
        st.bar_chart(df.groupby('type')['prix'].mean().sort_values(ascending = False).head(10))
    else:
        df['periode'] = df['annee'].astype(str) + '-' + df['mois'].astype(str).str.zfill(2)
        st.write('Températures moyennes par mois')
        st.line_chart(df.groupby('periode')[['tmax_maxmax', 'tmin_minmin']].mean())
        st.write('Température maximale moyenne par station')
        st.bar_chart(df.groupby('station')['tmax_maxmax'].mean().sort_values(ascending = False))

# 4. Formulaires d'évaluation
else:
    st.subheader("Évaluer l'application")
    st.markdown('* [Formulaire Kobo](' + KOBO_URL + ')')
    st.markdown('* [Formulaire Google Forms](' + GOOGLE_FORM_URL + ')')
