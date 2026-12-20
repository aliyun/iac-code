# 创建 SSL 证书（ALIYUN::CAS::SslCertificate）

产品入口：[SSL 证书（CAS）](knowledge://clouds/aliyun/products/cas/cas.md)。本专题覆盖由栈创建 SSL 证书、绑定域名、选择 CSR 来源与证书规格；已持有 PEM 证书与私钥只需纳管时见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)，按订单规格与服务时长下单时见[申请新证书](knowledge://clouds/aliyun/products/cas/certificate-order.md)。本页约束仅适用于 `ALIYUN::CAS::SslCertificate`，不外推到其他 CAS 资源。

## 何时采用与依赖

- 官方定义：本资源用于创建 SSL 证书（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-sslcertificate)）。它是创建型资源，不是只读查询；返回属性以本资源定义为准，不套用其他资源或只读查询的返回属性。
- 输入面向申请信息（品牌/类型、域名、联系人、验证方式、规格、可选 CSR），与 `Order` 下单字段（`DomainCnt`、`Period`、`Service`）、`Certificate` 上传字段（`Cert`、`Key`、`Name`）不是同一套输入，逐资源核对绑定；本资源无 `Period`，也不把订单的域名数量/时长约束外推为本资源域名上限。
- 本资源没有 `Cert`/`Key` 属性：把已有证书内容或私钥当作本资源输入是类型误用，上传纳管走 `Certificate` 路径。
- 申请可联系性与域名控制权是外部依赖：CA 经邮箱发送验证邮件、必要时电话核实；DNS 验证需添加 TXT 记录。域名与证书额度、联系人信息需在证书服务侧确认，模板不保证。
- 摘录所列属性均不允许更新：修改域名、CSR 或规格属属性值变更，不能原地更新。替换更新与退役保护的 ROS 通用语义见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)；该页迁移判断链针对 `Certificate`，本资源替换后的名称占用、额度等行为未核实，不照搬。

## 必填性核对（先于补属性）

- 官方属性表与 schema 摘要将各属性“必须”均标为否，即必填集合为空；只传调用方明确绑定的属性（如 `Domains`），不把 `ProductCode`、`CertBrand`、`CertType` 等可选字段臆断为必填，也不增设调用方未要求的参数。
- 不外推另一资源的必填项：`Order` 的必填 `CertBrand`/`CertType` 是订单资源的输入结论，不适用于本资源；本资源的同名属性仍为可选。
- `CertBrand`/`CertType`/`DomainType` 的组合注记在摘录中截断：条件必填与合法组合以调用方部署模式和官方资源页为准，“表里都可选”不等于任意省略或任意组合都能创建成功。调用方要求这些字段细节时以官方资源页为准；必填集合为空、`Domains` 约束、`Csr` 门槛、规格域名形态对应与输出属性名已核实，可直接用于模板判断。

## CSR 来源分支判据

判据只有一个：调用方是否已有为该域名手动生成的 CSR（官方描述为 OpenSSL 或 Keytool 生成）。两分支互斥，依据官方 `Csr` 属性说明（同上资源页）。调用方未给出 CSR 内容、也未要求自备时，默认即自动分支：省略 `Csr`，不新增 CSR 参数、条件或分支资源。

### 自备 CSR 分支

- 输入取舍：`Properties` 中传入 `Csr`（String），值是 CSR 文件内容本身，不是文件路径、证书公钥或私钥；通常经 `Ref` 绑定调用方参数，最短局部示意：`"Csr": { "Ref": "<CSR内容参数名>" }`。
- 合规检查：算法须为 RSA 或 ECC，RSA 长度大于等于 2048 位，短于该门槛（如 1024 位）不合规；`Csr` 可选只表示可省略、不等于可跳过算法检查，提交前核对 CSR 材料本身的算法与位数，离线核对不能替代。
- 官方仅对 RSA 给出长度门槛，ECC 要求未核实，不自行补限制；CSR 制作方法见官方资源页引用的“管理CSR”文档。不合规时重新生成，或业务允许且调用方未要求自备时改用自动分支。

### 自动创建 CSR 分支

- 输入取舍：不设置 `Csr`（`Properties` 中省略该属性），由 SSL 证书服务自动创建 CSR。
- 核对：调用方未要求自备才走本分支；不要同时传入 `Csr` 又期望自动创建。官方未说明空串或占位值等价于不设置，不用空串、`null` 或占位符冒充。
- 自动创建 CSR 不等于证书已签发或已部署；不臆造自动生成的 CSR 内容、私钥或签发状态。

### 两分支的共同边界

- 可检查差异只在 `Csr` 是否传入及内容来源；分支不改变品牌、类型、域名、规格等取值规则，也不是两条资源类型。
- 定稿回读：自备分支查 `Csr` 绑定 CSR 内容参数、算法位数已按门槛核对；自动分支查 `Properties` 无 `Csr` 键、未多声明 CSR 参数或条件。回读只核对输入取舍，签发与部署另行确认。
- 同一模板按“是否已有 CSR”开关条件化时：决定资源是否创建，则资源与依赖输出的 Outputs 挂同一条件（见入口“关键边界”），条件为假时不得引用未创建资源；只切换 CSR 来源、两分支都创建证书，则仍为同一资源类型，可检查差异只有 `Csr` 键的有无，其余属性与可用输出（`CertificateId`、`OrderId`）一致，输出对齐实际创建分支。属性级条件省略 `Csr` 无依据，需要时查[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)，不臆造。
- 开关是调用方提供的参数（类型与 `AllowedValues` 按调用方指定），不是资源属性；未要求条件化时不自行加条件、分支资源或元数据。
- CSR 是证书签名请求文件，不是私钥；本资源摘录未列出私钥输入属性，自备 CSR 与自动分支私钥的保管/获取方式未核实，查官方“管理CSR”文档，不臆造。
- CSR 提交后的 CA 审核、域名验证与签发属服务端流程，离线核对不证明签发成功、证书已部署或私钥与证书匹配。

## 规格与域名形态对应判据

适用于同一模板按域名形态（通配符/单域名）条件化申请证书、两分支共用规格参数的场景。判据是[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-sslcertificate)对每个 `ProductCode` 的逐条描述：先读官方描述确认规格域名形态，再与分支的 `Domains` 形态和 `DomainType` 对齐，不按代码中的 `1`、`w` 推断。

已核实对应：

- 通配符：`symantec-dv-1-starter`（DigiCert DV）、`symantec-ov-w-personal`（DigiCert OV）、`geotrust-dv-w-starter`（GeoTrust DV）。
- 单域名：`symantec-ov-1-personal`（DigiCert OV）、`geotrust-dv-1-starter`（GeoTrust DV）。

- **命名误导**：`symantec-dv-1-starter` 含 `1`，但官方描述为 DigiCert DV 通配符域名证书；漏读该条会让通配符分支误选单域名规格。规格代码命名不作判据，官方逐条描述才是。
- **`DomainType` 语义**：`all` 官方释义为混合域名，不是通配符；通配符由域名形态与规格描述表达，不能用 `DomainType: all` 代替通配符判据。
- **条件分支核对**：开关决定资源是否创建时，资源与依赖输出的 Outputs 挂同一条件（见入口“关键边界”）；只切换域名形态/规格、两分支都创建证书时，逐分支回读实际引用的 `ProductCode`、`Domains` 与 `DomainType`，按上文对应核对形态一致，输出对齐实际创建分支。共用规格参数时，`AllowedValues` 只列调用方指定且核实取值，并匹配各分支形态；不匹配则拆分参数或改选规格；属性级条件取值无依据，查[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)，不臆造。
- **组合边界**：其余 `ProductCode` 枚举及与 `CertBrand`、`CertType`、`DomainType` 的完整合法组合在摘录中截断：只确认上文条目，其余以官方资源页为准，不臆断合法组合；形态一致只是输入核对，不承诺 CA 审核、签发或部署结果。

## 影响选型的规格与域名约束

取值依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-sslcertificate)与 schema 摘要；截断处只给常见示例，完整枚举与组合规则查官方页。

- `Domains`（List）：绑定域名列表，schema 约束 `Length: Max 5, Min 1`，一次最多 5 个、至少 1 个；单域名申请也用列表传入。支持单域名与通配符域名（描述截断，完整格式查官方页）；超过 5 个域名不能一次覆盖。
- `DomainType`：已核实 AllowedValues `one`（单域名）、`multiple`（多域名）、`all`（混合域名）；与 `CertType`、`CertBrand` 的组合注记见上方必填性核对，形态判据见上方「规格与域名形态对应判据」。
- `CertBrand`：已核实 AllowedValues `Rapid`、`Globalsign`、`vTrus`、`Wosign`、`Digicert`、`Digicert pro`、`Geotrust`、`CFCA`；`Digicert pro` 含空格且大小写敏感。中文属性表把描述写作“SSL证书名称”，取值仍是品牌枚举，勿与 `Certificate` 的自定义 `Name` 混用。`CertType`：已核实 AllowedValues `DV`、`OV`、`EV`，按验证等级选择。
- `ProductCode`（可选，证书规格）：默认 `digicert-free-1-free` 为 3 个月个人测试证书（免费版，仅中国站），`symantec-free-1-free` 为 12 个月测试证书（pro，仅中国站）；跨站先确认站点。其余规格与域名形态对应见上方规格判据；枚举在摘录中截断，不是完整白名单，也不把订单的时长/增值服务字段外推为本资源规格。
- `CompanyName`：官方注记仅适用于申请 OV 证书（完整适用条件截断），其他等级不要凭字段名补填。
- `ValidateType`：已核实 AllowedValues `DNS`、`FILE`；DNS 为添加 TXT 记录验证域名所有权（描述截断），`FILE` 的具体操作查官方页。验证方式决定需要哪种域名控制权，属选型条件。
- `Email`、`Phone`、`Username`：申请联系人信息；`Username` 未指定时沿用最近联系人的注记截断，完整语义查官方定义。它们是请求输入，不在返回值中。

## 输出与下游引用

- 已核实的可用输出属性为 `CertificateId` 与 `OrderId`（同上资源页）。需要证书 ID 取 `CertificateId`，需要订单 ID 取 `OrderId`；两者含义不同，按调用方指定目标逐字核对，不混用。
- 取属性写法：`{"Fn::GetAtt": ["<证书逻辑ID>", "OrderId"]}`。不以 `Ref` 资源自身替代属性引用（`Ref` 返回语义未核实）。
- 不跨资源套用输出名：`Certificate` 的已核实输出是 `CertId`，`Order` 输出属性名未核实；本资源不得写 `CertId`，也不得把其他资源或 API 的猜测属性名写入 `Fn::GetAtt`。
- `Csr`、`Email`、`Phone`、`Domains` 等是输入，不得对其写 `Fn::GetAtt`。
- 外部输入逐项绑定调用方参数；调用方指定的逻辑 ID、参数名、绑定与写法优先。必填参数、`NoEcho`、条件挂载与 `Fn::Equals` 操作数顺序见[产品入口](knowledge://clouds/aliyun/products/cas/cas.md)“关键边界”；参数元数据取舍见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)“参数字段与元数据取舍”。

## 易错边界与证据边界

- 域名与证书额度、联系人有效性、域名验证与签发结果属服务端流程，离线核对不能替代，也不证明账号权限或部署生效。
- 只涉及创建输入与输出引用、未要求替换更新/退役/元数据时，入口与本页已足够。未确认字段以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-sslcertificate)与 ROS 资源目录为准，查不到保持未知、不补造字段，也不把 `Order`/`Certificate` 字段约束当作本资源依据。
