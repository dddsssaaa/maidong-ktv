"""Run inside the Haier workspace. Requires the original, unmodified 1.5.10 APK."""
from pathlib import Path
import os, hashlib, re, secrets, shutil, subprocess, zipfile, sys
here = Path(__file__).resolve().parent
os.chdir(here.parents[2])
version = int(sys.argv[1])
root = Path('.build/ktv')
bt = root.parent/'android-14'
apk = root/'original.apk'
base, work = root/'base',root/'patched'
output = Path(f'Maidong-KTV-1.5.10-Haier-API15-T{version}.apk')
aar = root/'conscrypt-android-2.2.1.aar'
if not aar.exists(): aar = next(Path('.build/source-gradle/caches/modules-2/files-2.1/org.conscrypt/conscrypt-android/2.2.1').glob('*/*.aar'))
def verify(path, digest):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=digest: raise ValueError(path)
verify(apk, 'ade384486760c8909f495fa2b727a5b13fe939481d8c608b1328706942856106')
verify(aar, 'c3ee2f2ba5aa9d30693c9b3889b72c971a2daf620ed1e516c77c497065356f01')
def run(*args):
    subprocess.run(list(map(str,args)), check=True)
def tool(*args):
    run('java','-jar','.build/apktool.jar',*args)
if not base.exists(): tool('d','-p',root/'fw','-o',base,apk)
def copy_changed(src,dst):
    if not Path(dst).exists() or Path(src).read_bytes()!=Path(dst).read_bytes():
        return shutil.copy2(src,dst)
    return dst
shutil.copytree(base,work,dirs_exist_ok=True,copy_function=copy_changed,ignore=shutil.ignore_patterns('arm64-v8a'))
# The five density buckets contain byte-identical 1024 px launchers.
for path in (work/'res').glob('mipmap-*/*.png'):
    if path.parent.name!='mipmap-xxxhdpi':
        assert path.read_bytes()==(work/'res/mipmap-xxxhdpi'/path.name).read_bytes()
        path.unlink()
# API 15 framework TextViews load these through TypedArray, outside AppCompat.
# Retain AppCompat's own vector self test and choose upstream's PNG alternatives.
for xml in (work/'res/drawable').glob('*.xml'):
    png=work/'res/drawable-xxhdpi'/(xml.stem+'.png')
    if '<vector' in xml.read_text() and png.exists() and png.stat().st_size>100:
        xml.unlink()
smali=work/'smali'
classes=root/'classes'
classes.mkdir(exist_ok=True)
with zipfile.ZipFile(aar) as z:
    z.extract('classes.jar',root)
    so='armeabi-v7a/libconscrypt_jni.so'
    (work/'lib'/so).write_bytes(z.read('jni/'+so))
android=Path('.build/source-sdk/platforms/android-33/android.jar')
run('javac','--release','8','-cp',f'{android}:{root}/classes.jar','-d',classes,here/'Compat.java')
run('java','-cp',bt/'lib/d8.jar','com.android.tools.r8.D8','--min-api','15','--lib',android,'--output',root/'extra.zip',root/'classes.jar',*classes.rglob('*.class'))
tool('d','-f','-r','-o',root/'extra',root/'extra.zip')
shutil.copytree(root/'extra/smali',smali,dirs_exist_ok=True)
def edit(path, before, after):
    path=work/path
    s=path.read_text()
    assert s.count(before)==1,(path,before)
    path.write_text(s.replace(before,after))
edit('apktool.yml','minSdkVersion: 19','minSdkVersion: 15')
edit('apktool.yml','versionName: 1.5.10',f'versionName: 1.5.10-haier.T{version}')
edit('apktool.yml','versionCode: 42',f'versionCode: {4200+version}')
edit('res/values/strings.xml','name="app_name">麦动<','name="app_name">麦动·海尔<')
edit('AndroidManifest.xml','<receiver android:enabled="true"','<receiver android:enabled="false"')
# Mirror directional XML attributes for the LTR TV.
for path in (work/'res/layout').glob('*.xml'):
    def mirror(m):
        tag=m.group()
        for name,side,val in re.findall(r'android:(\w+)(Start|End)="([^"]+)"',tag):
            key='android:'+name+('Left' if side=='Start' else 'Right')
            if key+'=' not in tag:
                tag=tag.replace('android:'+name+side+'=',f'{key}="{val}" android:{name}{side}=')
        return tag
    path.write_text(re.sub(r'<[^>]+>',mirror,path.read_text()))
helper='Lhaier/ktv/Compat;'
subs={'Landroid/os/Trace;':helper,'Landroid/view/View;->generateViewId(':helper+'->generateViewId(',
      'Ljava/util/Objects;->':helper+'->','Ljava/nio/charset/StandardCharsets;->':helper+'->',
      'Ljava/lang/Character;->isSurrogate(':helper+'->isSurrogate(',
      'Ljava/lang/Integer;->compare(':helper+'->compare(',
      'Landroid/view/View;->setBackground(':'Landroid/view/View;->setBackgroundDrawable(',
      'Landroid/widget/TextView;->setCompoundDrawablesRelative(':'Landroid/widget/TextView;->setCompoundDrawables(',
      'Landroid/app/Activity;->isDestroyed(':'Landroid/app/Activity;->isFinishing(',
      'Landroid/view/Display;->getRealMetrics(':'Landroid/view/Display;->getMetrics(',
      'Landroid/provider/Settings$Global;->getString(':'Landroid/provider/Settings$System;->getString('}
virtual=re.compile(r'invoke-virtual(\S* \{[^}]+\}, )(L[\w/$]+;)->(setMarginStart|setMarginEnd|setImportantForAccessibility|isAttachedToWindow|getAvailableBytes|withEndAction|addSuppressed)\(')
# AndroidX API wrappers were inlined by R8, even for some calls made on startup.
subs.update({
    '->setCompoundDrawablesRelativeWithIntrinsicBounds(':'->setCompoundDrawablesWithIntrinsicBounds(',
    '->getCompoundDrawablesRelative(':'->getCompoundDrawables(',
    '->setCompoundDrawablesRelative(':'->setCompoundDrawables(',
    '->postInvalidateOnAnimation(':'->postInvalidate(',
    '->getWindowSystemUiVisibility(':'->getSystemUiVisibility(',
    '->removeOnGlobalLayoutListener(':'->removeGlobalOnLayoutListener(',
    '->getPaddingStart(':'->getPaddingLeft(', '->getPaddingEnd(':'->getPaddingRight(',
    '->setPaddingRelative(':'->setPadding(',
    '->postOnAnimation(Ljava/lang/Runnable;)V':'->post(Ljava/lang/Runnable;)Z',
    '->postOnAnimationDelayed(Ljava/lang/Runnable;J)V':'->postDelayed(Ljava/lang/Runnable;J)Z',
    '->getParentForAccessibility(':'->getParent(',
    '->requestFitSystemWindows(':'->requestLayout(',
})
virtual=re.compile(virtual.pattern.replace('addSuppressed','addSuppressed|isLaidOut|getLayoutDirection|setLocale|setLayoutDirection|isAutoMirrored|setAutoMirrored|getAlphaCompat|getImportantForAccessibility|getAccessibilityLiveRegion|setAccessibilityLiveRegion|setContentChangeTypes|getTextLocale|setTextLocale|isPaddingRelative|getMinimumHeight|getMinimumWidth|getFitsSystemWindows|getTextAlignment|getTextDirection|setTextDirection|setTextAlignment|setHasTransientState|hasTransientState|getMaxLines|getMinLines|getIncludeFontPadding|getLineSpacingExtra|getLineSpacingMultiplier|isInLayout|isLayoutDirectionResolved|cancelPendingInputEvents'))
def redirect(m):
    if m[2].startswith(('Lm0/', 'Landroid/text/')):return m[0]
    if m[2]=='Landroid/graphics/drawable/Drawable;' and m[3].startswith('getMinimum'):return m[0]
    return 'invoke-static'+m[1]+helper+'->'+m[3]+'('+m[2]
for path in smali.rglob('*.smali'):
    if path.relative_to(smali).parts[0] in ('haier','org'):continue
    old=path.read_text()
    s=virtual.sub(redirect,old)
    for a,b in subs.items(): s=s.replace(a,b) if a.startswith('L') else re.sub(r'(Landroid/[\w/$]+;)'+re.escape(a),r'\1'+b,s)
    if old!=s:path.write_text(s)
def method(name,signature,body):
    path=smali/(name+'.smali')
    s,n=re.subn(r'(?ms)^(\.method [^\n]* '+re.escape(signature)+r'\n).*?^\.end method',lambda m:m[1]+body+'\n.end method',path.read_text())
    assert n==1,signature
    path.write_text(s)
main='com/local/ktv/MainActivity'
activity='smali/'+main+'.smali'
# Use upstream's native fallback. Never load the script bridge on ICS.
path=work/activity
s=path.read_text()
a=s.index('    sget-object v2, Le1/a;->v:Le1/a;',s.index('native song url resolver installed'))
b=s.index('    :cond_1d\n',a)
s=s[:a]+'''    const-string v2, "Haier API 15"
    invoke-virtual {v0, v2}, Le1/r;->b(Ljava/lang/String;)V
''' + s[b:]
a=s.index('    sget-object v2, Le1/f5;->b:Ljava/util/concurrent/atomic/AtomicBoolean;')
b=s.index('    sget-object v3, Le1/h;->a:Lq1/a;',a)
path.write_text(s[:a]+'    const/4 v2, 0x0\n'+s[b:])
for name,sig in [('e1/b','e()V'),(main,'checkAppUpdate(Z)V'),('e1/f5','b(Z)V'),('e1/f5','a(Ljava/lang/String;Ljava/lang/String;)V')]:
    method(name,sig,'    .locals 0\n    return-void')
# AppCompat was optimized against API 19. ICS needs the unmodified base context.
method('d/q','attachBaseContext(Landroid/content/Context;)V','''    .locals 0
    invoke-super {p0, p1}, Landroid/app/Activity;->attachBaseContext(Landroid/content/Context;)V
    return-void''')
method('n/l','a(Landroid/app/Activity;)Landroid/content/Intent;','''    .locals 0
    const/4 p0, 0x0
    return-object p0''')
edit('smali/p1/i.smali','iget-object v0, p1, Landroid/content/pm/ActivityInfo;->parentActivityName:Ljava/lang/String;','const/4 v0, 0x0')
edit('AndroidManifest.xml','<meta-data android:name="androidx.emoji2.text.EmojiCompatInitializer" android:value="androidx.startup"/>','')
# Read local metadata if present. Keep the UI usable on volumes too small for
# the compressed and uncompressed catalog, including when network sync fails.
method('e1/b','b()Ljava/io/File;','''    .locals 1
    sget-object v0, Le1/b;->b:Ljava/io/File;
    invoke-static {v0}, Lhaier/ktv/Compat;->database(Ljava/io/File;)Ljava/io/File;
    move-result-object v0
    return-object v0''')
s=path.read_text()
a=s.index('    :goto_1\n',s.index('.method private static final initializeDatabase$lambda$25('))
b=s.index('    iget-boolean v2, v3, Lr1/h;->a:Z',a)
s=s[:b]+'''    invoke-static {}, Le1/b;->b()Ljava/io/File;
    move-result-object v2
    invoke-static {v2}, Lhaier/ktv/Compat;->canSync(Ljava/io/File;)Z
    move-result v2
    if-eqz v2, :goto_6
''' + s[b:]
a=s.index('    iget-boolean p1, p1, Lr1/h;->a:Z',s.index('.method private static final initializeDatabase$lambda$25$lambda$24('))
b=s.index('    new-instance p1, Landroidx/emoji2/text/n;',a)
s=s[:a]+'''    iget-boolean p1, p1, Lr1/h;->a:Z
    if-nez p1, :ready
    const-string p1, "本地模式 · 请选择「本地」点歌"
    invoke-direct {p0, p1}, Lcom/local/ktv/MainActivity;->toast(Ljava/lang/String;)V
    :ready
''' + s[b:]
path.write_text(s)
for sig in ('forceDatabaseSync()V','confirmResetDatabase()V'):
    pattern=r'(?m)(^\.method private final '+re.escape(sig)+r'\n    \.locals )([0-9]+)\n'
    guard='''    invoke-static {}, Le1/b;->b()Ljava/io/File;
    move-result-object v0
    invoke-static {v0}, Lhaier/ktv/Compat;->canSync(Ljava/io/File;)Z
    move-result v0
    if-nez v0, :space
    const-string v0, "空间不足，请在 U 盘创建 MaidongKTV/database 目录后重启应用"
    invoke-direct {p0, v0}, Lcom/local/ktv/MainActivity;->toast(Ljava/lang/String;)V
    return-void
    :space
'''
    s,n=re.subn(pattern,lambda m:m[1]+str(max(1,int(m[2])))+'\n'+guard,path.read_text())
    assert n==1
    path.write_text(s)
# On ICS Cursor.close exists but Cursor does not implement java.io.Closeable.
for name in ('e1/i5.smali', 'e1/z.smali'):
    db=smali/name
    db.write_text(db.read_text().replace('Lm0/a;->d(Ljava/io/Closeable;Ljava/lang/Throwable;)V',
        helper+'->closeCursor(Landroid/database/Cursor;Ljava/lang/Throwable;)V'))
edit('smali/e1/b0.smali','const-wide/high16 v12, 0x3fe0000000000000L    # 0.5','const-wide/high16 v12, 0x3fd0000000000000L')
# Socket implements Closeable only from API 19. Calling invoke-interface on it can
# terminate Dalvik even after a successful response to the mobile client.
remote=smali/'d/r0.smali'
s=remote.read_text()
a=s.index('    check-cast v2, Ljava/net/Socket;')
b=s.index('    invoke-static {v9, v5}, Lm0/a;->d(',a)
before='Lm0/a;->d(Ljava/io/Closeable;Ljava/lang/Throwable;)V'
assert s[a:b].count(before)==3
remote.write_text(s[:a]+s[a:b].replace(before,helper+'->closeSocket(Ljava/net/Socket;Ljava/lang/Throwable;)V')+s[b:])
edit('smali/e1/i5.smali','Landroid/database/sqlite/SQLiteClosable;->close()V','Landroid/database/sqlite/SQLiteDatabase;->close()V')
# Expand the song predicate and its count together. The original matcher
# continues to populate pinyin / Chinese search arguments before the title.
matcher = '(Ljava/lang/String;Ljava/lang/String;Ljava/util/List;Ljava/util/ArrayList;)Ljava/lang/String;'
for registers in ('p1, v0, p0, p2', 'p1, v0, v3, v1'):
    call = 'invoke-static {' + registers + '}, Le1/i5;->v' + matcher
    edit('smali/e1/i5.smali', call, call.replace('->v(', '->haierTitle('))
with (smali/'e1/i5.smali').open('a') as db:
    db.write(f"""
.method private static haierTitle{matcher}
    .locals 1
    invoke-static {{p0, p1, p2, p3}}, Le1/i5;->v{matcher}
    move-result-object v0
    invoke-static {{v0, p0, p1, p3}}, {helper}->includeTitle(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/util/ArrayList;)Ljava/lang/String;
    move-result-object v0
    return-object v0
.end method
""")
edit('smali/androidx/activity/b.smali','const-wide/16 v10, 0x1388','const-wide/16 v10, 0x7530')
# Both song-search entry points can use the built-in local page offline.
for name in ['showSearchPage','showQuickSearchPage']:
    pattern=r'(?m)(^\.method private final '+name+r'\(\)V\n    \.locals )([0-9]+)\n'
    guard='''    iget-object v0, p0, Lcom/local/ktv/MainActivity;->library:Le1/y5;
    iget-object v0, v0, Le1/y5;->f:Le1/i5;
    invoke-virtual {v0}, Le1/i5;->g()Z
    move-result v0
    if-nez v0, :online_catalog
    invoke-direct {p0}, Lcom/local/ktv/MainActivity;->showLocalPage()V
    return-void
    :online_catalog
'''
    s,n=re.subn(pattern,lambda m:m[1]+str(max(1,int(m[2])))+'\n'+guard,path.read_text())
    assert n==1,name
    path.write_text(s)
# App has 796 MiB total on the shared volume. A 1 GiB default evicts every download.
for register in ('v4','v10'):
    edit('smali/e1/b0.smali',f'const-wide/high16 {register}, 0x3ff0000000000000L    # 1.0',f'const-wide/high16 {register}, 0x3fd0000000000000L')
edit(activity,'const-wide/high16 v9, 0x3ff0000000000000L    # 1.0','const-wide/high16 v9, 0x3fd0000000000000L')
edit('smali/e1/y5.smali','const-string v1, "/storage"','const-string v1, "/mnt/usb"')
edit('smali/e1/j6.smali','Ljavax/net/ssl/SSLContext;->getInstance(',helper+'->context(')
edit('smali/e1/j6.smali','Ljava/security/cert/CertificateFactory;->getInstance(',helper+'->certificates(')
edit('smali/e1/o.smali','invoke-virtual {v5}, Ljavax/net/ssl/SSLSocket;->startHandshake()V',
     'invoke-static {v5, v13}, '+helper+'->handshake(Ljavax/net/ssl/SSLSocket;Ljava/net/URI;)V')
edit('smali/f1/c.smali','const-wide/32 v4, 0x600000','const-wide/32 v4, 0x300000')
edit('smali/f1/c.smali','const-string v1, "framedrop"','const-wide/16 v2, 0x1\n    const-string v1, "framedrop"')
edit('smali/f1/c.smali','const-string v1, "opensles"','const-wide/16 v2, 0x0\n    const-string v1, "opensles"')
declared=set(re.findall(r'^\.method .*? (\S+)$',(smali/'haier/ktv/Compat.smali').read_text(),re.M))
for f in smali.rglob('*.smali'):
    for m in re.findall(r'Lhaier/ktv/Compat;->(\S+\(\S+)',f.read_text()):
        assert m in declared,(f,m)
tool('b','-p',root/'fw','-o',root/'unsigned.apk',work)
run(bt/'zipalign','-f','4',root/'unsigned.apk',root/'aligned.apk')
key=Path('Haier-Signing-Backup/maidong-haier.p12')
key.parent.mkdir(exist_ok=True,mode=0o700)
pw=key.with_suffix('.storepass')
if not key.exists():
    if not pw.exists():
        pw.touch(mode=0o600,exist_ok=False)
        pw.write_text(secrets.token_hex(24))
    run('keytool','-genkeypair','-alias','maidong','-keyalg','RSA','-keysize','2048','-storetype','PKCS12','-keystore',key,'-storepass:file',pw,'-validity','10000','-dname','CN=Haier Maidong Local')
    key.chmod(0o600)
signer=['java','-jar',bt/'lib/apksigner.jar']
run(*signer,'sign','--ks',key,'--ks-pass','file:'+str(pw),'--v1-signing-enabled','true','--v4-signing-enabled','false','--out',output,root/'aligned.apk')
run(*signer,'verify','--verbose','--min-sdk-version','15',output)
run(bt/'zipalign','-c','4',output)
print(output,hashlib.sha256(output.read_bytes()).hexdigest())
