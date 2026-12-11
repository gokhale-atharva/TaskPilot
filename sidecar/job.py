"""The handle lives only in this process. Windows reaps its descendants when it closes."""
import os
def own_job():
    if os.name!="nt":return None
    import win32api,win32job
    job=win32job.CreateJobObject(None,None)
    info=win32job.QueryInformationJobObject(job,win32job.JobObjectExtendedLimitInformation)
    info["BasicLimitInformation"]["LimitFlags"]|=win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    win32job.SetInformationJobObject(job,win32job.JobObjectExtendedLimitInformation,info)
    win32job.AssignProcessToJobObject(job,win32api.GetCurrentProcess())
    return job

