# WordPress 部署与媒体存储

## 安装与配置基础

- 应用镜像、容器和手工安装的目录、数据库及运行用户可能不同。使用 WP-CLI 时指定实际安装目录，以合适身份执行；`wp core is-installed` 可通过退出状态检查数据库中是否已有安装表。
- WP-CLI 是单独安装的管理工具，不能假设应用镜像已提供。官方 Phar 下载地址为 `https://raw.githubusercontent.com/wp-cli/builds/gh-pages/phar/wp-cli.phar`，先用 `php wp-cli.phar --info` 检查，再放入可执行 PATH；固定版本时使用已核实的发布资产地址，不按源码仓库路径拼接 Phar 下载链接。必要配置不能因 `wp` 不存在而跳过，安装方式见 [官方安装指南](https://make.wordpress.org/cli/handbook/guides/installing/)。
- `home` 是访客访问站点的地址，`siteurl` 是 WordPress 核心文件所在的访问地址。根目录安装时通常相同；子目录安装等情况下可以不同，按实际布局确定。
- `wp-config.php` 中的 `WP_HOME`、`WP_SITEURL` 可覆盖数据库选项，但不会同步改写数据库。根据实际配置来源，用 `wp option update` 或 `wp config set` 更新生效位置；已有配置满足要求时可直接复用。
- 地址常量须在 `require_once ABSPATH . 'wp-settings.php'` 加载 WordPress 之前定义，已有定义应更新并核对位置。直接向 `wp-config.php` 末尾追加 `WP_SITEURL`，虽可改变后续读取的站点地址，却不会更新初始化时已确定的 `WP_CONTENT_URL`，默认媒体 URL 仍可能使用原地址。
- 外部使用 HTTPS、代理回源使用 HTTP 时，WordPress 需要正确识别外部协议，避免登录跳转循环或生成错误协议的地址；转发头须来自已确认的代理。

对已确认采用根目录安装、且没有常量覆盖的站点，配置动作可以是以下形式；`SITE_URL` 来自实际部署输入，命令在确认的安装目录与合适身份下执行：

```bash
wp option update home "$SITE_URL"
wp option update siteurl "$SITE_URL"
```

采用配置文件常量时可使用下列命令。WP-CLI 默认在“停止编辑”注释前插入新定义；更新已有定义时仍须确认其位于 WordPress 加载之前，位置不正确时先移除原定义再插入，避免重复定义（[命令说明](https://developer.wordpress.org/cli/commands/config/set/)）：

```bash
wp config set WP_HOME "$SITE_URL" --type=constant
wp config set WP_SITEURL "$SITE_URL" --type=constant
```

## 上传目录与媒体 URL

- 默认上传位置通常为 `wp-content/uploads`，可受 `upload_path`、`WP_CONTENT_DIR`、`UPLOADS` 等设置影响；按年月分目录会追加相应子路径。
- 媒体 URL 可来自 `upload_url_path`，或由 `WP_CONTENT_URL` 等配置生成，`UPLOADS` 也可能影响结果。`wp_upload_dir()` 返回实际的 `basedir`、`baseurl`、子路径及错误，可用于核对生效配置。
- 配置完成后，在新加载的 WordPress 进程中核对 `wp_upload_dir(null, false, true)` 的 `baseurl` 与预期分发地址及对象前缀。站点地址读回正确不能替代媒体地址核对；已有 `upload_url_path`、`WP_CONTENT_URL` 等覆盖项也须一并检查。
- 同域全站使用 CDN 时，正确的站点地址及默认媒体配置可以直接生成该域名下的媒体 URL，无须另设媒体域名。独立媒体域名、插件或自定义目录则按实际配置核对 URL 前缀与文件相对路径。
- 换域名只更新站点地址，不会改写正文中的绝对链接。仅当文章、媒体等仍引用旧地址时才替换，空站无需批量替换。即使像旧网址，文章的 `guid` 也是[永久标识](https://developer.wordpress.org/advanced-administration/upgrade/migrating/#important-guid-note)，必须保留。
- 迁移前备份，按本站实际表前缀和迁移目标限定 `wp search-replace` 的范围，避免跨站的 `--all-tables`。只改正文链接时指定本站的 `<前缀>posts` 表和 `--include-columns=post_content`，不要连带修改选项和元数据。需替换多列时用 `--skip-columns=guid` 保护永久标识。使用支持序列化数据的替换方式，先加 `--dry-run` 预演，确认后只去掉这个开关，保持其他参数一致。

## 媒体存储接入方式

- **插件接入**：由媒体上传流程调用存储服务 API。按实际版本核对原文件、缩略图、删除同步及本地副本行为；插件自身选项与 WordPress 核心选项可能分别保存。OSS Aliyun 等对象存储插件可作为选型实例。
- OSS Aliyun 的安装标识是 `oss-aliyun`，已核实版本为 1.5.4，例如 `wp plugin install oss-aliyun --version=1.5.4 --activate`。该版本在 `oss_options.regional` 中保存 `oss-<region>`，不是 `endpoint` 字段。字段语义以[维护者源码](https://github.com/sy-records/aliyun-oss-wordpress/blob/master/aliyun-oss-wordpress.php)为准，不凭插件名称猜测安装标识和配置键。
- OSS Aliyun 1.5.4 上传时直接读取 WordPress 的原始 `upload_path`，并用它拆分文件路径；不能依赖核心对空值的默认处理。须将核心选项初始化为与实际布局一致的非空目录，标准布局可用 `wp option update upload_path wp-content/uploads`。只激活插件或只写入 `oss_options` 都不会完成这一步；空分隔符在 PHP 8 会使上传报错。
- 媒体 URL 以 WordPress 的生效配置为准，不以 `oss_options.upload_url_path` 为准；只写插件 JSON 不会同步核心选项。标准根目录布局下，正确的 `siteurl` 与默认媒体配置即可生成同域 CDN 地址，无须额外设置核心 `upload_url_path`；自定义媒体地址或目录时再显式配置并核对映射。
- OSS Aliyun 1.5.4 的 `nolocalsaving` 使用字符串选项：选案明确要求媒体不占本地磁盘时设置为字符串 `"true"`，JSON 布尔值 `true` 不等价；需要本地副本的方案按其要求保留，不一律删除。
- 配置回读只输出非敏感字段，例如 `wp option pluck oss_options bucket`（[命令说明](https://developer.wordpress.org/cli/commands/option/pluck/)）；不要将含 `accessKeyId`、`accessKeySecret` 的整个 `oss_options` 打印到初始化日志，也不要开启 `set -x`。需要比较敏感配置时静默校验，只返回成功或失败。
- **文件系统挂载**：在环境和文件操作兼容时，可将媒体目录接到远端存储。挂载或软链接改变读写位置，URL 仍由 WordPress 配置决定；以应用运行用户核对目录读写及相对路径映射。
- 具体存储身份、权限与部署编排见 [应用接入 OSS](knowledge://clouds/aliyun/products/oss/application-integration.md)，分发配置见 [CDN 回源与私有 OSS](knowledge://clouds/aliyun/products/cdn/origins.md)。

### 上传路径与 CDN 回源的完整映射

先用 `wp_upload_dir()` 确认实际 `basedir`、`baseurl` 及年月子路径，再确定存储布局。下面仅以本地上传根目录 `/srv/wordpress/wp-content/uploads`、媒体 URL 根地址 `https://www.example.com/wp-content/uploads` 为例；实际目录和域名来自应用配置，不固定使用这些示例值。

上传文件 `2026/12/photo.jpg` 后，本地路径为 `/srv/wordpress/wp-content/uploads/2026/12/photo.jpg`，页面地址为 `https://www.example.com/wp-content/uploads/2026/12/photo.jpg`。同一访问地址可以采用下面任一完整布局：

| 存储布局 | OSS 中的对象键 | CDN 到 OSS 的请求路径 |
| --- | --- | --- |
| 上传目录挂载 Bucket 的 `wp-content/uploads` 子目录 | `wp-content/uploads/2026/12/photo.jpg` | 保留 `/wp-content/uploads/2026/12/photo.jpg`，无需删除前缀 |
| 上传目录挂载整个 Bucket 的根目录 | `2026/12/photo.jpg` | 回源时将 `/wp-content/uploads/2026/12/photo.jpg` 转为 `/2026/12/photo.jpg` |

- 挂载点在本地叫什么，不会自动成为 OSS 对象前缀。子目录挂载须按工具要求准备远端目录，语法和前置条件见 [ossfs 挂载说明](https://help.aliyun.com/zh/oss/developer-reference/advanced-configurations)。
- 第二种布局需要实际的回源 URI 重写，例如匹配 `^/wp-content/uploads/(.*)$` 并转为 `/$1`；配置按对应 CDN 的功能和参数核实。仅设置条件源站、回源 HOST 或私有回源鉴权不会删除 URI 前缀；修改媒体访问域名也不会改变对象键。第一种布局则不能再套用该前缀删除，否则会查找另一条路径。
- 插件接入同样按其实际生成的对象键核对，不直接套用挂载目录的推导方式。最终要求是：**媒体 URL 经 CDN 路由及路径变换后指向的对象键，必须与上传实际写入的对象键相同**。用同一个代表性文件贯穿检查，不能分别看见上传配置和 CDN 配置就认为已接通。

## 应用验证

从 WordPress 媒体库入口上传代表性文件，核对原文件、必要的缩略图和返回的媒体 URL；使用远端存储或 CDN 时，继续核对对应对象与读取结果。配置核对可先在运行 WordPress 的环境中完成，公网访问验证以域名解析和证书就绪为前提。

## 参考资料

- [WP-CLI 安装与 Phar 下载](https://make.wordpress.org/cli/handbook/guides/installing/)
- [WordPress 配置与常量优先级](https://developer.wordpress.org/apis/wp-config-php/)
- [HTTPS 与反向代理](https://developer.wordpress.org/advanced-administration/security/https/)
- [上传目录与 URL：wp_upload_dir](https://developer.wordpress.org/reference/functions/wp_upload_dir/)
- [WP-CLI：检查安装状态](https://developer.wordpress.org/cli/commands/core/is-installed/)、[更新应用选项](https://developer.wordpress.org/cli/commands/option/update/)、[更新配置文件](https://developer.wordpress.org/cli/commands/config/set/)、[迁移已有内容地址](https://developer.wordpress.org/cli/commands/search-replace/)
- [OSS Aliyun 插件](https://wordpress.org/plugins/oss-aliyun/)及[维护者源码](https://github.com/sy-records/aliyun-oss-wordpress/blob/master/aliyun-oss-wordpress.php)
