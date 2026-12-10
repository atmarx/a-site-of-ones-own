# The settings a host is built with

Keep here the file your template's bootstrap reads, filled in for each host, **without its secrets**:

- a VM you bring: `bootstrap.env`, copied from `templates/proxmox/bootstrap/bootstrap.env.example`;
- a cloud host: the parameters file, copied from `templates/azure/parameters/`.

One file per host, named for the host.  Nothing reads this folder: the bootstrap runs before any of the platform's tools are on the host, so you hand it the file yourself.  It is here so that the day a host is rebuilt, what it was built with is written down.
