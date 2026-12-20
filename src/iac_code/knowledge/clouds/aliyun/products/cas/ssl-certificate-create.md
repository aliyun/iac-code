# 创建 SSL 证书（ALIYUN::CAS::SslCertificate）

产品入口：[SSL 证书（CAS）](knowledge://clouds/aliyun/products/cas/cas.md)。本专题覆盖由栈创建 SSL 证书、绑定域名并选择 CSR 来源的场景；已持有 PEM 证书与私钥、只需纳管时见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)，按订单规格与服务时长向 CA 下单时见[申请新证书](knowledge://clouds/aliyun/products/cas/certificate-order.md)。本页约束仅适用于 `ALIYUN::CAS::SslCertificate`，不外推到其他 CAS 资源。

## 何时采用与依赖

- 官方定义：本资源用于创建 SSL 证书（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-sslcertificate)）。它是创建型资源，不是只读查询；创建与只读查询各自支持的返回属性分别核对，返回属性以该创建型资源的定义为准，不套用其他资源的返回属性。
- 输入面向证书申请信息：品牌与类型、绑定域名、联系人、域名验证方式、证书规格、可选 CSR。与 `Order` 的下单字段（`DomainCnt`、`Period`、`Service`）和 `Certificate` 的上传字段（`Cert`、`Key`、`Name`）不是同一套输入，按调用方指定的类型逐资源核对绑定，不互相套用；本资源无 `Period`，也不要把订单的域名数量/时长约束外推为本资源域名上限。
- 本资源没有 `Cert`/`Key` 属性：把已有证书内容或私钥当作本资源输入是类型误用，上传纳管走 `Certificate` 路径。
- 申请可联系性与域名控制权是外部依赖：CA 通过联系人邮箱发送验证邮件、必要时电话核实；DNS 验证需要在域名解析中添加 TXT 记录。域名与证书额度、联系人信息需在证书服务侧确认，模板本身不保证。
- 摘录所列属性均标注不允许更新：修改已创建资源的域名、CSR 或规格属属性值变更，不能原地更新。替换更新与退役保护的 ROS 通用语义见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)；该页迁移判断链针对 `Certificate`，本资源替换后的名称占用、额度等行为未核实，不照搬其结论。

## 必填性核对（先于补属性）

- 官方属性表与 schema 摘要将本资源各属性的“必须”均标为否，即没有必填属性。按资源定义补齐必填属性时，本资源的必填集合为空；只传调用方明确绑定的属性（如域名列表 `Domains`），不把 `ProductCode`、`CertBrand`、`CertType` 等可选字段臆断为必填，也不为其增设调用方未要求的参数。
- 不外推另一资源的必填项：`Order` 的必填 `CertBrand`/`CertType` 是订单资源的输入结论，不适用于本资源；本资源的同名属性仍为可选。
- `CertBrand`/`CertType`/`DomainType` 的组合注记在摘录中截断：条件必填与合法组合以调用方给出的部署模式和官方资源页为准，不要把“表里都可选”理解为任意省略或任意组合都能创建成功，也不据截断摘录断言完整必填集合。只有当调用方要求使用这些被截断的可选字段细节时才需要查官方页；必填集合为空、`Domains` 约束、`Csr` 门槛与输出属性名均已核实，直接离线使用，不为“再确认一次”已核实结论额外发起网络查询。

## CSR 来源分支判据

判据只有一个：调用方是否已有为该域名手动生成的 CSR（官方描述为使用 OpenSSL 或 Keytool 生成）。两分支互斥，依据官方 `Csr` 属性说明（同上资源页），按可检查输入取舍。调用方只绑定域名等申请信息、未给出 CSR 内容也未要求自备时，默认即自动分支：省略 `Csr`，不为此新增 CSR 参数、条件或分支资源。

### 自备 CSR 分支

- 输入取舍：在 `Properties` 中传入 `Csr`（String），值是 CSR 文件的内容本身，不是文件路径，也不是证书公钥或私钥；通常经 `Ref` 绑定调用方参数，最短局部示意：`"Csr": { "Ref": "<CSR内容参数名>" }`。
- 合规检查：密钥算法须为 RSA 或 ECC；RSA 算法的密钥长度大于等于 2048 位。短于 2048 位的 RSA CSR 不满足官方约束，不能当作合规材料提交——漏读长度门槛就会把例如 1024 位的 RSA CSR 误判为可用。`Csr` 可选只表示可省略，不表示可跳过自备材料的算法检查。提交前须核对 CSR 材料本身的算法与位数，离线结构/取值核对不能替代。
- 官方只对 RSA 给出长度门槛，ECC 的曲线或长度要求未在已核实材料中给出，不自行补限制。CSR 制作方法见官方资源页引用的“管理CSR”文档。不合规时需重新生成合规 CSR，或在业务允许且调用方未要求自备时改用自动分支。

### 自动创建 CSR 分支

- 输入取舍：不设置 `Csr`（在 `Properties` 中省略该属性），由 SSL 证书服务自动创建 CSR。
- 核对：确认调用方没有要求自备 CSR；不要同时传入自备 `Csr` 又期望自动创建。官方未说明空字符串或占位值等价于不设置，不要用空串、`null` 或占位符冒充自动分支。
- 自动创建 CSR 不等于证书已签发或已部署；不臆造自动生成的 CSR 内容、私钥或签发状态。

### 两分支的共同边界

- 可检查差异只在 `Csr` 是否传入及其内容来源，其余属性仍按同一资源定义核对；分支不改变品牌、类型、域名等取值规则，也不是两条不同的资源类型。
- 定稿回读（离线可完成）：自备分支查 `Properties` 是否含 `Csr`、绑定的是否为 CSR 内容参数、材料算法与位数是否已按上文门槛核对；自动分支查 `Properties` 是否完全没有 `Csr` 键、且未多声明 CSR 参数或条件。回读只核对输入取舍，签发与部署结论另行确认。
- 同一模板按“是否已有 CSR”的开关条件化创建时，先分清开关控制什么：
  - **开关决定证书资源是否创建**：资源与依赖其输出的 Outputs 挂同一条件（写法见入口“关键边界”），条件为假时不得引用未创建资源。
  - **开关只切换 CSR 来源、两分支都要创建证书**：仍是同一资源类型，`Properties` 的可检查差异只有 `Csr` 键的有无（自备分支经 `Ref` 绑定 CSR 内容参数，自动分支不出现该键），其余属性与可用输出（`CertificateId`、`OrderId`）两分支一致，按调用方明确给出的表达方式落地，输出与下游引用对齐实际创建的那条。在一条资源内按条件省略 `Csr` 的属性级条件取值，本页已核实材料没有依据，需要时先查[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)或官方文档确认，不臆造其支持范围。
- 开关是调用方提供的参数（类型与 `AllowedValues` 按调用方指定），不是资源属性；调用方未要求条件化时不自行添加条件、分支资源或元数据。
- CSR 是证书签名请求文件，不是证书私钥；本资源摘录未列出私钥输入属性。自备 CSR 对应私钥的保管、自动分支私钥的保管与获取方式未在摘录中给出，查官方“管理CSR”文档确认，不臆造。
- CSR 提交后由 CA 审核、域名验证与签发属服务端流程，离线核对不证明签发成功、证书已部署或私钥与证书匹配。

## 影响选型的规格与域名约束

以下取值依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-sslcertificate)与其 schema 摘要；摘录截断处只给常见示例，完整枚举与组合规则查官方资源页。

- `Domains`（List）：绑定域名列表，schema 约束 `Length: Max 5, Min 1`，一次最多 5 个域名、至少 1 个；单域名申请也用列表传入。支持单域名与通配符域名（描述截断，完整格式要求查官方页）。超过 5 个域名不能靠本资源一次覆盖。
- `DomainType`：已核实 AllowedValues `one`（单域名）、`multiple`（多域名）、`all`（混合域名）；与 `CertType`、`CertBrand` 的组合注记见上方必填性核对。
- `CertBrand`：已核实 AllowedValues `Rapid`、`Globalsign`、`vTrus`、`Wosign`、`Digicert`、`Digicert pro`、`Geotrust`、`CFCA`；`Digicert pro` 含空格且大小写敏感。中文属性表描述写作“SSL证书名称”，取值仍为品牌枚举，不要与 `Certificate` 的自定义 `Name` 混用。`CertType`：已核实 AllowedValues `DV`、`OV`、`EV`，按验证等级选择。
- `ProductCode`（可选，证书规格）：默认 `digicert-free-1-free` 为 3 个月个人测试证书（免费版，仅中国站），`symantec-free-1-free` 为 12 个月个人测试证书（pro，仅中国站）；上述个人测试规格仅中国站可用，跨站选型先确认站点。其余为常见示例：`symantec-dv-1-starter`（DigiCert DV 通配符）、`symantec-ov-1-personal`（DigiCert OV 单域名）、`symantec-ov-w-personal`（DigiCert OV 通配符）、`geotrust-dv-1-starter`（GeoTrust DV 单域名）、`geotrust-dv-w-starter`（GeoTrust DV 通配符）；枚举在摘录中被截断，不是完整白名单，也不把订单资源的时长/增值服务字段外推为本资源规格。
- `CompanyName`：官方注记仅适用于申请 OV 证书（完整适用条件截断），其他等级不要凭字段名补填。
- `ValidateType`：已核实 AllowedValues `DNS`、`FILE`；DNS 为添加 TXT 记录验证域名所有权（描述截断），`FILE` 的具体操作查官方页。验证方式决定需要哪种域名控制权，属选型条件。
- `Email`、`Phone`、`Username`：申请联系人信息；`Username` 未指定时沿用最近添加联系人的注记在摘录中截断，完整语义查官方定义。它们是请求输入，不在返回值中。

## 输出与下游引用

- 已核实的可用输出属性为 `CertificateId` 与 `OrderId`（同上资源页）。需要证书 ID 取 `CertificateId`，需要订单 ID 取 `OrderId`；两者含义不同，按调用方指定的目标逐字核对，不混用。
- 取属性写法：`{"Fn::GetAtt": ["<证书逻辑ID>", "OrderId"]}`。不以 `Ref` 资源自身替代属性引用（`Ref` 返回语义未核实）。
- 不跨资源套用输出名：`Certificate` 的已核实输出是 `CertId`，`Order` 的输出属性名未核实；本资源不得写 `CertId`，也不得把其他资源或 API 返回的猜测属性名写入本资源 `Fn::GetAtt`。
- `Csr`、`Email`、`Phone`、`Domains` 等是输入，不得对其写 `Fn::GetAtt`。
- 外部输入逐项绑定调用方参数；调用方明确指定的逻辑 ID、参数名、绑定与函数写法优先。必填参数、`NoEcho`、条件挂载与 `Fn::Equals` 操作数顺序等通用规则见[产品入口](knowledge://clouds/aliyun/products/cas/cas.md)的“关键边界”；参数元数据取舍见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)的“参数字段与元数据取舍”。

## 易错边界与查询回退

- 域名与证书额度、联系人有效性、域名所有权验证与签发结果属服务端流程，离线结构与取值核对不能替代，也不证明账号权限或部署生效。
- 只涉及创建输入与输出引用、调用方未要求替换更新/退役/参数元数据时，入口与本页已足够，不必再读上传与订单专题。未确认字段的查询顺序、失败分类与重试、离线回退见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)的“官方 schema 查询与离线回退”（CAS 通用）；入口与本页已核实的约束可直接离线使用。检索失败不能证明资源不存在，也不能用来补造字段；不把 `Order` 或 `Certificate` 的字段约束当作本资源回退依据。
