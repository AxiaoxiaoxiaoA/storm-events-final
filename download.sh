#!/usr/bin/env bash

BASE="https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/"
years="2004 2005 2006 2007 2008 2009 2010 2011 2012 2013 2014 2015 2016 2017 2018 2019 2020 2021 2022 2023"

mkdir -p data/raw
curl -s "$BASE" -o data/raw/listing.html

echo "year,kind,created,filename" > data/record.csv

for kind in details fatalities locations; do
    for year in $years; do
        line=$(grep "StormEvents_${kind}-ftp_v1.0_d${year}_c" data/raw/listing.html | sort | tail -1)
        file=$(echo "$line" | cut -d'"' -f2)
        if [ -z "$file" ]; then
            echo "can't find $kind $year"
            exit 1
        fi
        created=$(echo "$file" | cut -d_ -f5 | cut -c2-9)
        echo "$year,$kind,$created,$file" >> data/record.csv
        if [ ! -f "data/raw/$file" ]; then
            echo "fetch $file"
            curl -s -f "$BASE$file" -o "data/raw/$file"
            if [ ! -s "data/raw/$file" ]; then
                echo "download failed: $file"
                exit 1
            fi
        fi
    done
done

echo "done, selected files are in data/record.csv"
