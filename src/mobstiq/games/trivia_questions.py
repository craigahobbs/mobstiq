# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
The trivia questions, by category - each is a question, its answer, and three wrong answers
"""


QUESTIONS = {
    'Animals': (
        ('What is the largest animal that has ever lived?', 'Blue whale', 'Megalodon', 'Argentinosaurus', 'African elephant'),
        ('How many hearts does an octopus have?', 'Three', 'One', 'Two', 'Eight'),
        ('What is the only mammal that can truly fly?', 'Bat', 'Flying squirrel', 'Sugar glider', 'Colugo'),
        ('What is a baby kangaroo called?', 'Joey', 'Kit', 'Cub', 'Pup'),
        ('Which bird lays the largest egg?', 'Ostrich', 'Emu', 'Albatross', 'Condor'),
        ('What do giant pandas mostly eat?', 'Bamboo', 'Fish', 'Eucalyptus', 'Honey'),
        ('Which animal is the fastest on land?', 'Cheetah', 'Lion', 'Pronghorn', 'Greyhound'),
        ('What is a group of lions called?', 'A pride', 'A pack', 'A herd', 'A colony'),
        ('How many legs does a lobster have?', 'Ten', 'Six', 'Eight', 'Twelve'),
        ('Which animal sleeps standing up?', 'Horse', 'Bear', 'Dog', 'Rabbit'),
        ('Which of these is a marsupial?', 'Koala', 'Sloth', 'Lemur', 'Beaver'),
        ("What color is a polar bear's skin?", 'Black', 'White', 'Pink', 'Gray')
    ),
    'Science': (
        ('What planet is closest to the Sun?', 'Mercury', 'Venus', 'Mars', 'Earth'),
        ('What gas do plants take in to make food?', 'Carbon dioxide', 'Oxygen', 'Nitrogen', 'Hydrogen'),
        ("What is the chemical symbol for gold?", 'Au', 'Go', 'Gd', 'Ag'),
        ('How many bones does an adult human have?', '206', '186', '226', '306'),
        ('What is the hardest natural substance?', 'Diamond', 'Quartz', 'Granite', 'Iron'),
        ('What force keeps us on the ground?', 'Gravity', 'Magnetism', 'Friction', 'Inertia'),
        ('Which planet has the most mass?', 'Jupiter', 'Saturn', 'Neptune', 'Earth'),
        ('What is the largest organ of the human body?', 'Skin', 'Liver', 'Lungs', 'Brain'),
        ('At sea level, water boils at how many degrees Celsius?', '100', '90', '112', '212'),
        ('What part of a cell holds most of its DNA?', 'Nucleus', 'Membrane', 'Ribosome', 'Cytoplasm'),
        ('How long does sunlight take to reach the Earth?', 'About 8 minutes', 'About 8 seconds', 'About 1 hour', 'About 1 day'),
        ('What is the most common gas in the air?', 'Nitrogen', 'Oxygen', 'Carbon dioxide', 'Argon')
    ),
    'Geography': (
        ('What is the largest ocean?', 'Pacific', 'Atlantic', 'Indian', 'Arctic'),
        ('What is the capital of Australia?', 'Canberra', 'Sydney', 'Melbourne', 'Perth'),
        ('What is the capital of Canada?', 'Ottawa', 'Toronto', 'Montreal', 'Vancouver'),
        ('Which country has the largest area?', 'Russia', 'Canada', 'China', 'United States'),
        ('What is the smallest country in the world?', 'Vatican City', 'Monaco', 'San Marino', 'Malta'),
        ('On which continent is the Sahara?', 'Africa', 'Asia', 'Australia', 'South America'),
        ('What is the tallest mountain above sea level?', 'Mount Everest', 'K2', 'Kilimanjaro', 'Denali'),
        ('Machu Picchu is in which country?', 'Peru', 'Mexico', 'Chile', 'Bolivia'),
        ('Which U.S. state is the largest?', 'Alaska', 'Texas', 'California', 'Montana'),
        ('Which river runs through Paris?', 'Seine', 'Rhine', 'Thames', 'Danube'),
        ('Which country is shaped like a boot?', 'Italy', 'Greece', 'Portugal', 'Norway'),
        ('What is the capital of Japan?', 'Tokyo', 'Kyoto', 'Osaka', 'Seoul')
    ),
    'Food & Drink': (
        ('What is the main ingredient in guacamole?', 'Avocado', 'Lime', 'Cucumber', 'Green pepper'),
        ('What is tofu made from?', 'Soybeans', 'Rice', 'Milk', 'Chickpeas'),
        ('Which nut is used to make marzipan?', 'Almond', 'Walnut', 'Cashew', 'Pecan'),
        ('Which spice, by weight, is the most expensive?', 'Saffron', 'Vanilla', 'Cinnamon', 'Cardamom'),
        ('Sushi comes from which country?', 'Japan', 'China', 'Thailand', 'Vietnam'),
        ('What fruit is dried to make a prune?', 'Plum', 'Grape', 'Fig', 'Date'),
        ('What is hummus mostly made of?', 'Chickpeas', 'Lentils', 'Potatoes', 'Peas'),
        ('Which pasta is shaped like a bow tie?', 'Farfalle', 'Penne', 'Rigatoni', 'Fusilli'),
        ("Which of these is, to a botanist, a berry?", 'Banana', 'Strawberry', 'Raspberry', 'Blackberry'),
        ('What gives bread its bubbles?', 'Yeast', 'Salt', 'Butter', 'Sugar'),
        ('Which country is the home of feta cheese?', 'Greece', 'France', 'Turkey', 'Spain')
    ),
    'Movies & TV': (
        ('In "Finding Nemo", what kind of fish is Nemo?', 'Clownfish', 'Goldfish', 'Blue tang', 'Pufferfish'),
        ('What is the name of the cowboy in "Toy Story"?', 'Woody', 'Buzz', 'Rex', 'Andy'),
        ("Which wizarding school does Harry Potter go to?", 'Hogwarts', 'Durmstrang', 'Beauxbatons', 'Narnia'),
        ('What color pill does Neo take in "The Matrix"?', 'Red', 'Blue', 'Green', 'White'),
        ('What does the "E.T." alien want to do?', 'Phone home', 'Rule the world', 'Find his cat', 'Eat pizza'),
        ('What is the name of the snowman in "Frozen"?', 'Olaf', 'Sven', 'Hans', 'Frosty'),
        ('Where do the Simpsons live?', 'Springfield', 'Quahog', 'South Park', 'Bikini Bottom'),
        ('Who lives in a pineapple under the sea?', 'SpongeBob SquarePants', 'Ariel', 'Dory', 'Aquaman'),
        ('In "The Lion King", who is Simba\'s father?', 'Mufasa', 'Scar', 'Rafiki', 'Zazu'),
        ('Which movie has the line "I\'ll be back"?', 'The Terminator', 'RoboCop', 'Predator', 'Die Hard'),
        ('What vehicle is the time machine in "Back to the Future"?', 'DeLorean', 'Mustang', 'Corvette', 'Beetle')
    ),
    'Music': (
        ('How many strings does a standard guitar have?', 'Six', 'Four', 'Five', 'Eight'),
        ('How many keys does a full-size piano have?', '88', '76', '64', '100'),
        ('Which band sang "Hey Jude"?', 'The Beatles', 'The Rolling Stones', 'Queen', 'The Who'),
        ('Which band sang "Bohemian Rhapsody"?', 'Queen', 'ABBA', 'Pink Floyd', 'Led Zeppelin'),
        ('ABBA came from which country?', 'Sweden', 'Norway', 'Denmark', 'Finland'),
        ('Who was called the "King of Pop"?', 'Michael Jackson', 'Elvis Presley', 'Prince', 'Stevie Wonder'),
        ('Which composer wrote "Für Elise"?', 'Beethoven', 'Mozart', 'Bach', 'Chopin'),
        ('Which of these is a woodwind instrument?', 'Clarinet', 'Trumpet', 'Violin', 'Tuba'),
        ('What does "piano" mean in sheet music?', 'Softly', 'Loudly', 'Quickly', 'Slowly')
    ),
    'Sports & Games': (
        ('How many players from one soccer team are on the field?', '11', '9', '10', '12'),
        ('How many squares are on a chessboard?', '64', '48', '81', '100'),
        ('What sport is played at Wimbledon?', 'Tennis', 'Golf', 'Cricket', 'Rugby'),
        ('In golf, what is one stroke under par called?', 'Birdie', 'Eagle', 'Bogey', 'Albatross'),
        ('How many rings are on the Olympic flag?', 'Five', 'Four', 'Six', 'Seven'),
        ('How many points is a touchdown worth, before the extra point?', 'Six', 'Three', 'Five', 'Seven'),
        ('What is a perfect score in ten-pin bowling?', '300', '100', '200', '360'),
        ('Which chess piece only moves diagonally?', 'Bishop', 'Rook', 'Knight', 'Pawn'),
        ('How many dots are on a standard six-sided die?', '21', '18', '20', '24'),
        ('What animal is Sonic?', 'Hedgehog', 'Porcupine', 'Mouse', 'Fox'),
        ('What was Mario\'s job in his first game, "Donkey Kong"?', 'Carpenter', 'Plumber', 'Chef', 'Pilot')
    ),
    'History': (
        ('In what year did people first land on the Moon?', '1969', '1959', '1965', '1972'),
        ('Who was the first president of the United States?', 'George Washington', 'Thomas Jefferson', 'John Adams', 'Abraham Lincoln'),
        ('Which ship sank on its first voyage in 1912?', 'Titanic', 'Lusitania', 'Britannic', 'Mayflower'),
        ('Who painted the Mona Lisa?', 'Leonardo da Vinci', 'Michelangelo', 'Raphael', 'Van Gogh'),
        ('In what year did the Berlin Wall fall?', '1989', '1979', '1985', '1991'),
        ('The ancient Olympics began in which country?', 'Greece', 'Italy', 'Egypt', 'Turkey'),
        ('Which people built Machu Picchu?', 'Inca', 'Maya', 'Aztec', 'Olmec'),
        ('Who wrote "Romeo and Juliet"?', 'William Shakespeare', 'Charles Dickens', 'Jane Austen', 'Homer'),
        ('Which country gave the Statue of Liberty to the United States?', 'France', 'England', 'Spain', 'Italy'),
        ('Which city was buried when Vesuvius erupted in the year 79?', 'Pompeii', 'Rome', 'Athens', 'Troy')
    ),
    'Grab Bag': (
        ('How many sides does a hexagon have?', 'Six', 'Five', 'Seven', 'Eight'),
        ('How many minutes are in a day?', '1,440', '1,240', '2,400', '3,600'),
        ('What color do you get by mixing blue and yellow paint?', 'Green', 'Purple', 'Orange', 'Brown'),
        ('What is the Roman numeral for 50?', 'L', 'C', 'D', 'X'),
        ('Which is the only even prime number?', '2', '4', '6', '0'),
        ('How many U.S. states start with the letter "A"?', 'Four', 'Two', 'Three', 'Five'),
        ('What does the "www" in a web address stand for?', 'World Wide Web', 'Wide World Web', 'Web Wide World', 'World Web Wide'),
        ('Which language has the most native speakers?', 'Mandarin Chinese', 'English', 'Spanish', 'Hindi'),
        ('How many zeros are in one million?', 'Six', 'Five', 'Seven', 'Nine'),
        ('What is the only letter that isn\'t in any U.S. state\'s name?', 'Q', 'X', 'Z', 'J'),
        ('How many cards are in a standard deck, without jokers?', '52', '48', '50', '54'),
        ('Which month has an extra day in a leap year?', 'February', 'January', 'June', 'December')
    )
}
