# Linux 软件包安装与源码编译

在已有 ECS 上安装软件或通过云助手下发脚本前，先核实目标机的发行版、架构、已装版本与启用的软件源。镜像名称和其他机器的安装记录只能作为线索。返回 [ECS 产品指南](knowledge://clouds/aliyun/products/ecs/ecs.md)。

## 镜像与脚本兼容性

有初始化脚本时，先按脚本依赖确定支持的发行版和版本。把条件写入 `ImageId` 参数说明，筛选候选和推荐值时应用相同条件，部署前核对所选镜像。只写 Linux 或只筛地域、规格不能保证脚本可用。

例如脚本依赖 Ubuntu 软件源和 `apt-get` 时，限定相应的 Ubuntu 镜像。需要兼容多个系统时，按实际发行版选择[包管理工具](https://help.aliyun.com/zh/oos/getting-started/how-a-patch-manager-works)和包名，例如 Rocky Linux 9 用 `dnf`。未适配的镜像应在部署前说明原因并排除。

## 私网实例安装软件

先核对实例到软件源的出网路径。公网负载均衡只提供入口。保留现有可用源，尤其是公共镜像预置的内网源。阿里云软件源中 `mirrors.aliyun.com` 需要公网出口，ECS 可用内网地址 `http://mirrors.cloud.aliyuncs.com`。没有可达源时说明需要的仓库或网络条件，不擅自增加付费出口。

[阿里云软件源](https://help.aliyun.com/zh/ecs/user-guide/manage-and-use-linux-software-repositories)

按发行版、版本和架构选仓库。Ubuntu x86_64 使用 `/ubuntu/`，ARM 核对 `ubuntu-ports`。检查实际启用的 `/etc/apt/sources.list` 和 Ubuntu 24.04 默认的 deb822 文件 `/etc/apt/sources.list.d/ubuntu.sources`。两种文件可能只存在其一，改写和校验都只读现存文件，不能因缺少另一种格式而判定无源。

需要换源时同时处理主仓库和安全更新源，保留套件、组件和签名校验。刷新索引并检查安装结果，失败时让同步命令以非零状态退出。

[Ubuntu 24.04 默认的 deb822 文件](https://documentation.ubuntu.com/release-notes/24.04/)

## 软件源与排除策略

- 在使用 DNF 的系统上（如 Alibaba Cloud Linux），用 `dnf repolist --enabled` 查看启用的源。以 LNMP 为例，安装前用 `dnf list --available --showduplicates nginx` 核对 Nginx 候选。确认 PHP、MySQL 等所选版本可用，缺少目标版本时先说明并核实来源，不能直接降级。
- Nginx 等包出现 `filtered out by exclude filtering` 时，检查 `/etc/dnf/dnf.conf` 和 `/etc/yum.repos.d/*.repo` 中的 `exclude`、`excludepkgs` 和 `includepkgs`。区分策略过滤、仓库不可用与确实无候选。不能从单台实例推断整个发行版缺包。
- 让预检结果决定是否安装。查询失败或没有目标候选时保留诊断信息，停止该包的安装，不要用 `|| true` 忽略后再试装。遇到过滤时说明需要确认的策略。获准例外后，仅在必要的事务中针对对应配置段处理，核对实际变更范围。不要改写全局配置或给所有安装命令统一加 `--disableexcludes=all`。[DNF 配置](https://dnf.readthedocs.io/en/latest/conf_ref.html) · [命令选项](https://dnf.readthedocs.io/en/latest/command_ref.html)

## 编译开关与依赖

先确定所选功能需要的开发包和版本。安装后、运行 `configure` 前检查编译环境实际能否找到兼容的头文件和库。包安装成功也可能版本不符。

以 PHP 8.5 的 ZIP 扩展为例，启用 `--with-zip` 前要验证 libzip。可查 `libzip-devel` 候选。将目标源码 `ext/zip/config.m4` 中包含库名和全部版本条件的表达式交给 `pkg-config --exists "$requirements"`。不要只比较最低版本或自行拆分条件，以免漏掉排除的版本。[PHP ZIP 安装说明](https://www.php.net/manual/en/zip.installation.php) · [PHP 8.5 构建条件](https://github.com/php/php-src/blob/PHP-8.5/ext/zip/config.m4)

- 必选依赖不满足时，先补齐并复验，仍不满足就停止并说明缺项。不要只记录告警后继续编译。
- 可选依赖不满足时，去掉对应开关并告知影响，保留其余功能与版本。依赖满足时保留已选扩展。
