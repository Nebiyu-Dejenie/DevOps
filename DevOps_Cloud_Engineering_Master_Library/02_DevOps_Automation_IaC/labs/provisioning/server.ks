# Kickstart for the RHEL family and openEuler (check the options for your version). Checked with ksvalidator, not installed.
# ATTENTION: clearpart deletes the disk named here. Use it only for new, empty servers.
text
url --url=http://mirror.bank.lab/os/
lang en_US.UTF-8
keyboard us
timezone Africa/Addis_Ababa --utc
network --bootproto=dhcp --device=link --activate --hostname=new-server.bank.lab
rootpw --lock
user --name=labadmin --groups=wheel --lock
sshkey --username=labadmin "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIReplaceThisWithYourOwnPublicKey000000000 lab"
firewall --enabled --service=ssh
selinux --enforcing
ignoredisk --only-use=/dev/disk/by-path/pci-0000:00:05.0-scsi-0:0:0:0
clearpart --all --initlabel
bootloader --location=mbr
reqpart --add-boot
part pv.01 --size=30000 --grow
volgroup vg0 pv.01
logvol / --vgname=vg0 --name=root --size=12000 --fstype=xfs
logvol /var --vgname=vg0 --name=var --size=10000 --fstype=xfs
logvol /var/log --vgname=vg0 --name=log --size=5000 --fstype=xfs
logvol swap --vgname=vg0 --name=swap --size=2000
reboot --eject
%packages
@^minimal-environment
chrony
python3
%end
%post --log=/root/ks-post.log
systemctl enable chronyd sshd
date > /etc/installed-at
%end
