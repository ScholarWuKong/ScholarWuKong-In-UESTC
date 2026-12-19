使用方法：
1.将bison.zip解压缩某个目录中，比如c:\bison，此时该目录下有bin, data等目录
2.修改用户/系统的环境变量，将c:\bison\bin加到PATH中
3.增加用户/系统的环境变量BISON_PKGDATADIR, 将值设置为c:\bison\data
4.增加用户/系统的环境变量M4，将值设置为c:\bison\bin\m4.exe

在命令行中就可以用bison和flex了。
这里编译的是cygwin下的bison 3.7和flex-2.6.4，只能在64位windows下运行（windows 7, windows 10等）