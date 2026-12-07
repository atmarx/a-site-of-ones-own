# Utilities

Small things for someone deciding whether this platform fits what they host today.  None of them is part of the platform, and a host that runs it needs none of them.

Each one only reads.  It changes nothing and sends nothing anywhere.

## How big are your sites?

The platform gives each site a limit on disk and refuses an upload over a set size.  As shipped that is 2 GB a site, which is the control panel's own default and yours to change, and 64 MB an upload.  Whether those suit you depends on the sites you already have, so measure them.

| File | Where it runs | What it tells you |
|---|---|---|
| `wordpress-site-sizes.ps1` | Windows, PowerShell 5.1 or later | Each WordPress site's size, how much of it is uploads, its largest upload |
| `wordpress-site-sizes.sh` | Linux | The same |
| `database-sizes.sql` | MySQL or MariaDB | Each database's size |

```powershell
.\wordpress-site-sizes.ps1 -Root D:\sites
```

```bash
sudo ./wordpress-site-sizes.sh /var/www
mysql -u root -p < database-sizes.sql
```

The two scripts find a site by its `wp-config.php`, write one line per site to `wordpress-site-sizes.csv`, and print a summary.

**Tried:** the Linux script, on a made-up tree.  **Not tried:** the PowerShell script, which was written without a Windows machine to run it on, and the query against a real server.  Read them first.  They are short.

### Reading the numbers

- **A new site here is about 140 MB before anyone adds anything.**  That is WordPress, the catalog's plugins and a theme, and it is the same for every site.  What is left of a site's size is what its people put there.
- **Half, and nine in ten.**  If nine in ten of your sites are well under the limit, the limit is a ceiling nobody notices.  If half are near it, raise it before you start.
- **The few over the limit.**  Look at what they hold.  Photographs kept at full size are an ordinary reason and a larger limit answers it.  Video and data sets are a sign the site is doing a job that belongs somewhere else; this platform is for sites, and says so.
- **An upload over 64 MB.**  That file would be refused here.  One or two are usually a recording that can be linked instead.  Many means the cap is wrong for you.
- **A large database.**  Rarely content.  Most often a plugin's log or a form plugin keeping every entry, and worth knowing about before it is moved anywhere.
- **The total** is roughly what a first night's backup has to carry, before compression, and what a rebuild has to bring back.

The limits are per site and are not set aside in advance: a host for a hundred sites needs room for what they hold, not a hundred times the limit.

The CSV names each site's folder.  If you share the numbers with anyone, the names can stay with you.
