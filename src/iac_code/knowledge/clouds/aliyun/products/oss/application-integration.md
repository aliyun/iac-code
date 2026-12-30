# 应用接入 OSS 对象存储

返回 [OSS 产品指南](knowledge://clouds/aliyun/products/oss/oss.md)。

## 何时采用

适用于应用上传附件、CMS 媒体卸载、下载分发等需要实际读写 OSS 的方案。先区分交付范围：仅准备存储资源，还是把应用的某项功能接入存储。后者需要同时落实资源、访问身份和应用配置；创建 Bucket 或输出其地址只是准备工作。

## 先确定数据链路

- 服务端上传：应用通过 SDK、原生存储后端或插件写入 OSS；确认谁发起请求、使用什么身份，以及对象键如何生成。
- 客户端直传：由可信服务提供受限签名或临时授权，并由应用记录上传结果；浏览器跨域访问时再配置相应 CORS，不将服务端上传一律当作跨域请求处理。
- 读取与上传分别设计：应用可以直接读 OSS、生成签名 URL，或让用户通过 CDN 访问。上传 Endpoint 与对外访问域名可以不同；CDN 回源授权不授予应用上传能力。
- 选择当前应用实际支持的接入方式，核实其版本、依赖、凭证提供者和操作范围。优先复用原生能力或维护中的插件；将“支持某个 SDK”进一步核实到应用是否真的使用了相应能力。
- 大文件（如超过 1 GB）使用分片上传（Multipart Upload），并确认接入工具或 SDK 的分片能力与相应授权（见下文身份与权限）。

## 身份与权限

- 以请求主体确定授权。服务端应用、客户端直传和 CDN 回源各有自己的身份与权限；按业务所需授予目标 Bucket 或对象范围内的读写操作，包括实际需要的分片上传、元数据读取或删除能力。
- RAM Policy 与 Bucket Policy 是不同的授权位置，按账号关系与权限边界选用；没有 Bucket Policy 本身不表示不能访问。网络可达、公网域名存在或同地域内网互通也不表示已获授权。
- OSS 权限策略的 `Resource` 按操作级别填写。Bucket 级用 `acs:oss:*:*:<bucket>`，对象级用 `acs:oss:*:*:<bucket>/<object_name>`。region 写 `*`，账号字段可用 `*` 或明确的 Bucket 所属账号 ID。ROS 中通过资源引用或 `Fn::Sub` 绑定实际 Bucket，格式见[授权语法与元素](https://help.aliyun.com/zh/oss/user-guide/authorization-syntax-and-elements)。
- OSS 对象读写授权可在 `Resource` 的对象名中用通配符 `*` 匹配前缀、后缀或两者的组合。例如 `acs:oss:*:*:<bucket>/*.csv` 匹配桶内以 `.csv` 结尾的对象，`acs:oss:*:*:<bucket>/reports/*.csv` 还限定了 `reports/` 前缀。只允许指定扩展名时，保留后缀限制，写成 `reports/*` 或 `<bucket>/*` 会包含其他文件。匹配只检查对象名，不校验文件内容。
- `oss:ListObjects`、`oss:ListMultipartUploads` 是 Bucket 级操作；`oss:GetObject`、`oss:PutObject`、`oss:DeleteObject`、`oss:AbortMultipartUpload` 是对象级操作。列举分片上传与中止某个对象的分片上传使用不同级别的资源，按此分组授予目标 Bucket 和对象前缀权限。
- 空字段不等于通配符，不使用 `acs:oss:::<bucket>` 等省略写法。分别核对 Bucket 级操作与对象级操作对应的 `Resource`；策略语法校验通过不代表运行时已获授权，实际访问结果以目标操作的鉴权为准。
- 优先使用运行环境和应用确实支持的角色或可续期凭证提供者。临时凭证须同时处理 Token 与刷新；一次性填写 STS 值不能作为长期运行的凭证方案。ECS 实例角色方式依赖对应运行环境，不能只填写角色名就假设在其他计算产品中可用。
- 明确凭证来源、注入与轮转方式，复用已确认的受限身份或按授权范围创建。使用密钥模式时限制权限与保管范围；`NoEcho` 只是显示控制，不能替代对脚本、命令记录和应用配置中敏感值的保护。验证日志只输出脱敏后的必要字段，不打印包含凭证的完整配置。
- 保留已选方案的访问控制。私有 Bucket 可以由被授权的应用访问；核实接入工具是否会改写对象 ACL，避免应用上传后意外公开对象。
- 使用 ossfs 1.x 时，按其挂载行为授权，不能只给上传权限。官方最低操作集为 `oss:GetObject`、`oss:ListObjects`、`oss:DeleteObject`、`oss:PutObject`、`oss:AbortMultipartUpload`、`oss:ListMultipartUploads`；其中 Bucket 级列表操作与对象级操作的资源范围分别配置，均限制在目标 Bucket 或所需前缀。

## 应用配置与路径映射

- 将实际的 Bucket、地域、Endpoint、凭证来源、对象前缀和访问地址传给应用的存储配置。新建资源通过模板引用连接到应用配置，复用资源通过已核实的标识连接；仅放在 Outputs 中不会使应用自动使用它。
- 区分可推导配置与必要外部输入：资源标识、地址和可确定的应用设置由模板引用或初始化提供；已有凭证引用等不可推导值作为明确输入收集。输入尚未补齐时仍保留完整的参数化接入配置，不把整项应用接入改成部署后的手工任务。
- 对象键是完整路径，前缀是其中一部分。例如对象键为 `uploads/2026/12/photo.jpg` 时，未做路径重写的访问 URL 应携带相同路径。区分访问域名、对象前缀和应用字段要求的 URL 前缀：当应用会在 URL 前缀后追加相对文件名时，URL 前缀应包含对象前缀，不能只填写域名；以应用实际拼接规则核对最终 URL，避免目录重复或遗漏。
- 经过 CDN 时，将应用生成的 URL、CDN 匹配条件、URI 重写和最终 OSS 对象键一起核对；同域名分流与独立静态域名都以选中方案为准。具体回源配置见 [CDN 回源与私有 OSS](knowledge://clouds/aliyun/products/cdn/origins.md)。
- 根据应用行为处理原文件、派生文件和记录中的地址，例如缩略图、附件元数据与删除同步；明确保留本地副本的策略，上传成功后再清理应删除的本地文件，上传失败时保留可恢复的数据。
- 文件系统挂载时，对象键按挂载根目录内的相对路径生成；软链接、bind mount 不会把本地目录名自动加入对象键。核对这一相对路径与访问 URL、回源重写是否一致。运行身份与挂载身份可能不同，应按应用用户设置 `uid`、`gid`、`umask` 等访问条件，并以该用户验证目录可读写；root 自测不能替代应用身份核对，具体参数见 [ossfs 挂载与访问权限](https://help.aliyun.com/zh/oss/developer-reference/advanced-configurations)。

## 初始化与交付

- 应用需要安装组件、启用后端或写入配置时，将必要初始化纳入部署编排。复用已有应用时核实接入点与现有配置，避免覆盖用户数据或擅自重装应用。
- 在 ROS 中按计算产品选择对应初始化资源，例如 `ALIYUN::ECS::RunCommand` 或 `ALIYUN::SWAS::RunCommand`；属性以当前 Schema 为准。依赖包含资源就绪、必要授权完成和应用可配置，脚本应可重复执行并报告失败，需等待完成时使用同步执行。
- ossfs 1.x 需要重启后保留挂载时，按挂载文档配置启动机制。例如使用 `fuse` 类型的 fstab 行应为 `ossfs#<Bucket> <挂载点> fuse _netdev,url=https://<OSS-Endpoint>,allow_other,... 0 0`（六个字段）；不能在 `fuse` 类型下将裸 Bucket 名当成挂载助手，也不能只做一次性挂载后假设重启仍然生效。
- 安装、启用组件和写入必要配置等关键命令须检查退出状态，不能吞掉错误后继续输出成功；只有明确可忽略的情况才单独处理。成功标记以必要配置和结果核实为前提。
- 依赖用户提供的域名、授权或已有应用信息时，明确具体前提及其影响；仍将可以自动完成的接入配置写入模板。只有经确认已接通的现有应用才能按既有配置复用；未确认的“部署后自行配置”说明不代表接入已实现。
- 模板审查核对引用、权限、初始化内容和地址映射；命令返回成功还需结合其必要结果判断。实际读写效果通过允许的测试环境或部署后验证，分别记录已验证与待验证的部分。

## 应用专题与验收

应用自身的配置位置和行为查对应专题，例如 [WordPress 部署与媒体存储](knowledge://common/applications/wordpress.md)。根据应用选择插件、原生后端或兼容的文件系统挂载方式，分别核对上传写入与页面生成的访问地址，不固定为某一种插件。

验收应从应用正常入口上传代表性文件，核对 OSS 对象和必要派生文件、应用记录的访问地址及实际读取内容。独立 SDK 上传成功只验证该身份与请求路径，不替代应用接入验证。

官方参考：[访问控制与授权](https://help.aliyun.com/zh/oss/user-guide/permissions-and-access-control-overview)、[RAM Policy](https://help.aliyun.com/zh/oss/user-guide/ram-policy/)、[凭证提供者及刷新](https://help.aliyun.com/zh/oss/developer-reference/oss-php-configure-access-credentials)、[浏览器直传](https://help.aliyun.com/zh/oss/user-guide/form-upload)、[对象命名与前缀](https://help.aliyun.com/zh/oss/user-guide/object-overview)、[ECS RunCommand](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecs-runcommand)、[SWAS RunCommand](https://help.aliyun.com/zh/ros/developer-reference/aliyun-swas-runcommand)、[NoEcho 参数语义](https://help.aliyun.com/zh/ros/user-guide/overview-10)。

[ossfs 1.x 使用限制与最低权限](https://help.aliyun.com/zh/oss/developer-reference/ossfs-overview)。
