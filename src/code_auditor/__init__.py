from  importlib.metadata import version
#from importlib.metadata import PackageNotFoundError

def get_version()->str:
  
    return version("code-auditor")

