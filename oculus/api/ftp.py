import ftplib
import os
import fnmatch

class Ftp:

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return Ftp.instance

    # инициализация
    def __init__(self, *args, **kwargs):
        self.base_folder = kwargs['base_folder']
        self.path_ftp = kwargs['path']
        self.host = kwargs['host']
        self.ftp_user = kwargs['user']
        self.ftp_password = kwargs['password']
        self.ftp_connectionion = self.__connection(self.host, self.ftp_user, self.ftp_password)

    # создание ftp соединения
    def __connection(self, host, user, password):
        try:
            ftp_connectionion = ftplib.FTP(host)
            ftp_connectionion.login(user, password)
            return ftp_connectionion
        except Exception as err:
            print("[ERROR]: Ошибка соединения с FTP:", str(err))

    def FtpRmTree(self, ftp, path):
        """Recursively delete a directory tree on a remote server."""
        wd = ftp.pwd()
        try:
            names = ftp.nlst(path)
        except ftplib.all_errors as e:
            # some FTP servers complain when you try and list non-existent paths
            print('FtpRmTree: Could not remove {0}: {1}'.format(path, e))
            return
        for name in names:
            if os.path.split(name)[1] in ('.', '..'): continue
            print('FtpRmTree: Checking {0}'.format(name))
            try:
                ftp.cwd(name)  # if we can cwd to it, it's a folder
                ftp.cwd(wd)  # don't try a nuke a folder we're in
                self.FtpRmTree(ftp, name)
            except ftplib.all_errors:
                ftp.delete(name)
        try:
            ftp.rmd(path)
        except ftplib.all_errors as e:
            print('FtpRmTree: Could not remove {0}: {1}'.format(path, e))

    # удаление папки на FTP (рекурсия)
    def delete_from_ftp(self, path):
        wd = self.ftp_connection.pwd()
        try:
            self.ftp_connection.cwd(path)
            names = self.ftp_connection.nlst()
        except ftplib.all_errors as err:
            print("[ERROR]: Ошибка чтения папки на FTP {0}: {1}".format(wd + path, err))
            return
        for name in names:
            if os.path.split(name)[1] in ('.', '..'): continue
            try:
                self.ftp_connection.cwd(name)  # если можем зайти, значит это папка
                self.ftp_connection.cwd(wd)  # don't try a nuke a folder we're in
                #FtpRmTree(self.ftp_connection, name)
            except ftplib.all_errors:
                self.ftp_connection.delete(name)
        try:
            self.ftp_connectionion.rmd(wd + path)
            print("[INFO]: Успешное удаление с FTP {0}: ".format(wd + path))
        except ftplib.all_errors as err:
            print("[ERROR]: Ошибка удаления папки на FTP {0}: {1}".format(wd + path, err))

    # загрузка файлов на FTP
    def download_to_ftp(self, path, ID):
        print("[INFO]: Начата загрузка файлов на FTP.")
        self.ftp_connection.cwd(self.path_ftp)
        # Удаление папки если она существует ###################################
        #if './' + ID in self.ftp_connection.nlst():
        #    delete_from_ftp(ID) # удаляем папку на FTP вместе с содержимым
        #    self.ftp_connection.close()
        #    self.ftp_connection = ftplib.FTP(host)
        #    self.ftp_connection.login(ftp_user,ftp_password)
        #    self.ftp_connection.cwd('http/Photo/Medosmotr/')
        #    self.ftp_connection.mkd(ID) # создаем папку на FTP
        #else:
        #    self.ftp_connection.mkd(ID) # создаем папку на FTP
        ########################################################################
        try:
            if './' + ID in self.ftp_connection.nlst():
                self.ftp_connection.cwd(ID) # переходим в папку
            else:
                self.ftp_connection.mkd(ID) # создаем папку на FTP
                self.ftp_connection.cwd(ID) # переходим во вновь созданну папку
        except Exception as err:
            print("[ERROR]: Ошибка создания новой папки на FTP: ",str(err))
        try:
            filenames = os.listdir(path) # список всех файлов в локальной папке
            k = 0
            for filename in filenames:
                if ((fnmatch.fnmatch(filename, '*.png')) or (fnmatch.fnmatch(filename, '*.mp4'))):
                    k = k+1
                    local_file = os.path.join(path, filename) # полный путь к локальному файлу
                    with open(local_file, "rb") as f:
                        self.ftp_connection.storbinary("STOR %s" % (filename), f) # загрузка локального файла на сервер
            print("[INFO]: Успешная загрузка на FTP: " + str(k) + " файлов")
            return True
        except Exception as err:
            print("[ERROR]: Ошибка загрузки файлов на FTP. ", str(err))
            return False
        finally:
            self.ftp_connection.close()

    # загрузка фото с FTP
    def download_from_ftp(self, id, guid):
        try:
            inner_folder = os.path.join(self.base_folder, 'data')
            local_directory = os.path.join(inner_folder, id)
            if not os.path.exists(local_directory):
                host = ''
                ftp_user = ''
                ftp_password = ''
                self.ftp_connection = ftplib.FTP(host)
                self.ftp_connection.login(ftp_user,ftp_password)
                self.ftp_connection.cwd('http/Photo/' + id + '/' + guid + '/')
                filenames = self.ftp_connection.nlst()
                len_pb = len(filenames) #
                print("[INFO] count_files = " + str(len_pb))
                for filename in filenames:
                    if fnmatch.fnmatch(filename, '*.png') or fnmatch.fnmatch(filename, '*.avi'):
                        local_file = os.path.join(local_directory, filename)
                        with open(local_file, 'wb') as local_file: # Создаем локальный файл в режиме двоичной записи
                            self.ftp_connection.retrbinary('RETR ' + filename, local_file.write) # Открываем файл на сервере и делаем его копию в локальный файл
                self.ftp_connection.close() # закрываем соединение
        except Exception as err:
            print("[ERROR]: Ошибка загрузки файлов с FTP. ",str(err))