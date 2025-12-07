import sys
from reader import tcf_to_csv

def main():
    if len(sys.argv) != 3:
        print("Usage: python custom_to_csv.py input.tcf output.csv")
        return
    in_path = sys.argv[1]
    out_path = sys.argv[2]
    tcf_to_csv(in_path, out_path)
    print("Converted TCF ->", out_path)

if __name__ == '__main__':
    main()
