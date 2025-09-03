def read_user_information(filename='user_information.txt'):
    try:
        with open(filename, 'r') as infile:
            return infile.read()
    except FileNotFoundError:
        with open(filename, 'w') as infile:
            pass
        return ""

def write_user_information(data, filename='user_information.txt'):
    with open(filename, 'w') as outfile:
        outfile.write(data)

def main():
    data = read_user_information()
    print("Read from file:")
    print(data)
    new_data = data + "\nNew information added."
    write_user_information(new_data)

if __name__ == "__main__":
    main()