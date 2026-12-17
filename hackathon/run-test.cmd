@echo off
C:\Users\prakathishwaran.mani\Downloads\apache-jmeter-5.6.3\bin\jmeter.bat -n -f -t gift-rush.jmx -JtestPassword=%1 -Jsample_variables=email,orderNumber,expectedTotal -l results.jtl -e -o report
