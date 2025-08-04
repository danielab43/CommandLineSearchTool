import requests
from bs4 import BeautifulSoup
from time import sleep
import json

invertedIndex = {}
print("Search Tool")
while(True):
    command = input(">> ")
    commandParts = command.split()
    match commandParts[0].lower():
        case "quit":
            break
        case "build":

            # crawler starts with a set of URLs called the seeds, seeds are added to a URL queue.
            visited = []
            seed = 'https://quotes.toscrape.com/'
            URLQueue = []
            URLQueue.append(seed)

            while URLQueue:
                sleep(6)

                # A URL is taken from the queue and the page is downloaded.
                downloadURL = URLQueue.pop(0)
                try:
                    response = requests.get(downloadURL)

                except requests.exceptions.RequestException:
                    print(f"Error Fetching {downloadURL}")
                    continue

                if response.status_code == 200:
                    html = response.text
                else:
                    print(f"Failed to fetch page {response.status_code}") 
                visited.append(downloadURL)
                
                # When the page is downloaded, it is parsed for link tags that lead to other URLs
                parsedHtml = BeautifulSoup(html, "html.parser")
                for link in parsedHtml.find_all('a'):
                    href = link.get('href')

                    # Only internal links to be crawled 
                    if(href[0] == '/'):
                        fetchedURL = seed + href[1:]

                        # If link has been downloaded previously, we don't want to vist it again
                        if(fetchedURL not in visited) and (fetchedURL not in URLQueue):
                            URLQueue.append(fetchedURL)
                
                # Parse the readable text to create a list of tokens 
                text = parsedHtml.get_text(separator=' ', strip = True).lower() + " "
                words = []
                currentWord = ""
                for character in text:
                    # Space indicated the end of a token
                    if character.isspace():

                        # Don't count empty words
                        if currentWord:

                            # Handle tokens ending with a period separately 
                            if currentWord[-1] in ".":
                                # Count number of periods
                                periodCount = 0
                                for char in currentWord:
                                    if char in ".":
                                        periodCount += 1

                                # 2 or more periods indicates an abbreviation
                                if periodCount >= 2:
                                    words.append(currentWord)
                                    currentWord = ""
                                
                                # 1 period indicates the end of a sentence
                                else:
                                    words.append(currentWord[:-1])
                                    currentWord = ""

                            else:    
                                words.append(currentWord)
                                currentWord = ""
                    # Periods only wanted when folling a number or letter
                    elif character == '.':
                        # Decimals
                        if currentWord and currentWord[-1].isdigit():
                            currentWord += character
                        # Abbreviations
                        elif currentWord and currentWord[-1].isalpha():
                            currentWord += character 
                    # Only want tokens consisting of alphabet or numbers or wanted punctuation  
                    elif character.isalnum() or character in "-'’":
                        currentWord += character

                # Loop through 
                for index, word in enumerate(words):
                    if word not in invertedIndex:
                        invertedIndex[word] = {}
                    
                    if downloadURL not in invertedIndex[word]:
                        invertedIndex[word][downloadURL] = []
                    
                    invertedIndex[word][downloadURL].append(index)
                
                print(f"Crawled {len(visited)} pages. Queue: {len(URLQueue)}")
                
            with open('invertedIndex.json', 'w') as file:
                json.dump(invertedIndex, file, indent = 1)
        case "load":
            try:
                with open("invertedIndex.json", "r") as file:
                    invertedIndex = json.load(file)
                print("Index loaded successfully.")
            except FileNotFoundError:
                print("Error: No index file found. Run 'build' first.")
            except json.JSONDecodeError:
                print("Error: Invalid JSON format in invertedIndex.json")
        case "print":
            if invertedIndex:
                if len(commandParts) < 2:
                    print("Usage: print <word>")
                else:
                    word = commandParts[1].lower()
                    if word in invertedIndex:
                        print(f"Inverted index for '{word}':")
                        for url, count in invertedIndex[word].items():
                            print(f"  {url}: {count}")
                    else:
                        print(f"'{word}' not found in index.")
            else:
                print("Inverted Index not loaded, Please try load first")
        case "find":
            if invertedIndex:
                if len(commandParts) < 2:
                    print("Usage: find <phrase>")
                else:
                    # Get the user query and split it into terms
                    query = " ".join(commandParts[1:])
                    terms = [t.lower() for t in query.split() if t]

                    # Find pages which contain at least one of the terms
                    relevantPages = []
                    for term in terms:
                        if term in invertedIndex:
                            for page in invertedIndex[term]:
                                if page not in relevantPages:
                                    relevantPages.append(page)

                    scoredPages = []
                    # Loop through all relevant pages
                    for page in relevantPages:
                        # Get term positions for all query terms present in current page being scored
                        termPositions = {}
                        for term in terms:
                            if term in invertedIndex and page in invertedIndex[term]:
                                termPositions[term] = invertedIndex[term][page]

                        # Calculate base score (sum of term frequencies)
                        baseScore = sum(len(positions) for positions in termPositions.values())

                        # Check for exact phrase matches if all terms are present
                        phraseCount = 0
                        if len(termPositions) == len(terms):
                            firstTerm = terms[0]
                            for firstPos in termPositions[firstTerm]:
                                isPhase = True
                                for i, term in enumerate(terms[1:], 1):
                                    expectedPos = firstPos + i
                                    if term not in termPositions or expectedPos not in termPositions[term]:
                                        isPhase = False
                                        break
                                if isPhase:
                                    phraseCount += 1
                        
                        # Calculate the total score, score is boosted if exact phrase is in page
                        totalScore = baseScore + (phraseCount * 10)
                        scoredPages.append((page, totalScore, phraseCount))
                    
                    # Sort first by desc of total scores, secondary desc exact phrase count, final tie break of page url
                    scoredPages.sort(key= lambda x: (-x[1], -x[2], x[0]))

                    print(f"Relevant pages for given query: '{query}'")
                    for page, score, count in scoredPages:
                        print(f"   {page}")
            else:
                print("Inverted Index not loaded, Please try load first")
        case _:
            print("Unknown command. Available commands: build, load, print, find, quit.")

                    
                