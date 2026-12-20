# 创建 SSL 证书（ALIYUN::CAS::SslCertificate）

产品入口：[SSL 证书（CAS）](knowledge://clouds/aliyun/products/cas/cas.md)。本专题覆盖由栈创建 SSL 证书、选择品牌/验证等级、CSR 来源、规格与域名形态；已持有 PEM 证书与私钥只需纳管，或按订单规格与服务时长下单，属其他 CAS 路径，从产品入口按需导航。本页约束仅适用于 `ALIYUN::CAS::SslCertificate`。

入口与本页已覆盖该资源的用途、路径边界、已核实必填性、品牌/验证等级枚举、CSR、规格/域名形态与输出；已核实结论可直接用于模板判断，官方链接用于来源追溯而非必读核对，除出现未覆盖字段、组合截断、来源冲突或调用方明确要求原始 schema 外，不需要另查官方页或其他 CAS 专题。

## 何时采用、依赖与生效条件

- 官方定义：本资源用于创建 SSL 证书（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-sslcertificate)），是创建型资源、不是只读查询；返回属性以本资源定义为准。
- 输入面向申请信息，与 `Order`（`DomainCnt`、`Period`、`Service`）、`Certificate`（`Cert`、`Key`、`Name`）不是同一套输入；本资源无 `Period`，也没有 `Cert`/`Key`；订单的域名数量/服务时长约束不外推为本资源域名上限。把已有证书内容、私钥或订单字段当作本资源输入是类型误用。
- 依赖与生效条件：CA 可经邮箱发送验证邮件、必要时电话核实；DNS 验证需添加 TXT 记录。域名与证书额度、联系人信息、域名验证与签发结果需在证书服务侧确认；模板提交申请不证明审核通过、已签发、已部署或证书与私钥匹配。
- 必填判据只认官方属性表/schema 摘要的“必须”标注；已核实的官方摘录将本资源列出的输入属性均标为可选且不允许更新，没有可自动补的必填属性。联系人、域名验证等服务侧流程需要不等于 ROS 属性必填，调用方未绑定时不要自行补参数或属性。修改域名、CSR 或规格属属性值变更，不能原地更新；替换后的名称占用、额度等行为未核实，不照搬 `Certificate` 的迁移结论。

## 品牌/类型逐字取值判据

适用于同一模板按条件分支或参数选择证书品牌与验证等级。可选性以上节“已列出的输入属性均标可选”为准，只传调用方明确绑定的属性，不增设调用方未要求的参数。取值依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-sslcertificate)，逐字使用、不改大小写或空格：

- `CertBrand`：`Rapid`、`Globalsign`、`vTrus`、`Wosign`、`Digicert`、`Digicert pro`、`Geotrust`、`CFCA`；`Digicert pro` 含空格且大小写敏感。中文表描述写作“SSL证书名称”，取值仍是品牌枚举，勿与 `Certificate` 的 `Name` 混用。
- `CertType`：`DV`、`OV`、`EV`，按验证等级选择；`Order` 同名必填属性是订单资源输入结论，不套用到创建路径。
- 经参数提供品牌/验证等级时，`AllowedValues` 只列调用方指定且与上表逐字一致的取值；逐字取值判断在本页闭环，不需要为此另查下单专题或官方页。
- 分支只切换品牌/验证等级、两分支都创建证书时仍为同一资源类型，输出对齐实际创建分支；条件挂载规则见[产品入口](knowledge://clouds/aliyun/products/cas/cas.md)“关键边界”。
- 组合规则未核实：`CertBrand`/`CertType`/`DomainType` 的组合注记在摘录中截断，条件必填与合法品牌×验证等级×域名类型组合不推断、不写成校验白名单；需要特定组合时查官方资源页，查不到保持未知。

## CSR 来源判据

判据只有一个：调用方是否已有为该域名手动生成的 CSR（官方描述为 OpenSSL 或 Keytool 生成）。调用方未给出 CSR 内容、也未要求自备时，省略 `Csr`，不新增 CSR 参数、条件或分支资源。

- **自备 CSR**：`Properties` 中传入 `Csr`（String），值是 CSR 文件内容本身，不是文件路径、证书公钥或私钥；通常经 `Ref` 绑定调用方参数，最短局部示意：`"Csr": { "Ref": "<CSR内容参数名>" }`。算法须为 RSA 或 ECC，RSA 长度大于等于 2048 位；官方仅对 RSA 给出长度门槛，ECC 要求未核实，CSR 制作方法见官方“管理CSR”文档。
- **自动创建 CSR**：不设置 `Csr`，由 SSL 证书服务自动创建 CSR。不要同时传入 `Csr` 又期望自动创建，也不用空串、`null` 或占位符冒充“不设置”（官方未说明其等价）。
- **共同边界**：两分支差异只有 `Csr` 是否传入及内容来源，不改变品牌、类型、域名、规格等取值规则；属性级条件省略 `Csr` 无依据。CSR 不是私钥；本资源摘录未列出私钥输入属性，私钥保管/获取方式未核实。

## 规格与域名形态判据

适用于同一模板按通配符/单域名条件化申请、两分支共用规格参数的场景。判据是[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-sslcertificate)对每个 `ProductCode` 的逐条描述：先读描述确认规格域名形态，再与分支的 `Domains` 形态和 `DomainType` 对齐，不按代码中的 `1`、`w` 推断。

- 通配符：`symantec-dv-1-starter`（DigiCert DV）、`symantec-ov-w-personal`（DigiCert OV）、`geotrust-dv-w-starter`（GeoTrust DV）。
- 单域名：`symantec-ov-1-personal`（DigiCert OV）、`geotrust-dv-1-starter`（GeoTrust DV）。
- `symantec-dv-1-starter` 含 `1`，但官方描述为 DigiCert DV 通配符域名证书；规格代码命名不作判据。`DomainType: all` 官方释义为混合域名，不是通配符；通配符由域名形态与规格描述表达。
- 条件分支核对：逐分支回读实际引用的 `ProductCode`、`Domains` 与 `DomainType`，按上文对应核对形态一致，输出对齐实际创建分支。共用规格参数时，`AllowedValues` 只列调用方指定且核实取值，并匹配各分支形态；不匹配则拆分参数或改选规格。
- 其余 `ProductCode` 枚举及完整合法组合在摘录中截断：只确认上文条目，其余以官方资源页为准，不臆断；形态一致只是输入核对，不承诺审核、签发或部署。

## 其他会影响配置的输入

取值依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-sslcertificate)与 schema 摘要；截断处只给常见示例，完整枚举与组合规则查官方页。

- `Domains`（List）：绑定域名列表，schema 约束 `Length: Max 5, Min 1`，一次最多 5 个、至少 1 个；单域名申请也用列表传入。支持单域名与通配符域名（描述截断，完整格式查官方页）。
- `DomainType`：已核实 AllowedValues `one`（单域名）、`multiple`（多域名）、`all`（混合域名）；形态判据见上方「规格与域名形态判据」，组合规则见上方「品牌/类型逐字取值判据」。
- `ProductCode`：证书规格；默认 `digicert-free-1-free` 为 3 个月个人测试证书（免费版，仅中国站），`symantec-free-1-free` 为 12 个月测试证书（pro，仅中国站）；跨站先确认站点。其余规格与域名形态对应见上方规格判据；枚举在摘录中截断，不是完整白名单，也不外推订单的时长/增值服务字段。
- `CompanyName`：官方注记仅适用于申请 OV 证书（完整适用条件截断），其他等级不要凭字段名补填。
- `ValidateType`：已核实 AllowedValues `DNS`、`FILE`；DNS 为添加 TXT 记录验证域名所有权（描述截断），`FILE` 的具体操作查官方页。验证方式决定需要哪种域名控制权，属选型条件。
- `Email`、`Phone`、`Username`：申请联系人信息；`Username` 未指定时沿用最近联系人的注记截断，完整语义查官方定义。它们是请求输入，不在返回值中。

## 输出与下游引用

- 已核实输出属性为 `CertificateId` 与 `OrderId`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-sslcertificate)）：需要证书 ID 取 `CertificateId`、订单 ID 取 `OrderId`，含义不同、不混用，按调用方指定目标逐字核对。
- 取属性写法：`{"Fn::GetAtt": ["<证书逻辑ID>", "OrderId"]}`。不以 `Ref` 资源自身替代属性引用（`Ref` 返回语义未核实）。
- 不跨资源套用输出名：`Certificate` 的已核实输出是 `CertId`，`Order` 输出名未核实；本资源不得写 `CertId`，也不把猜测属性名写入 `Fn::GetAtt`。`Csr`、`Email`、`Phone`、`Domains` 等是输入，不得对其写 `Fn::GetAtt`。
- 外部输入逐项绑定调用方参数，调用方指定的逻辑 ID、参数名、绑定与写法优先；必填参数、`NoEcho`、条件挂载与 `Fn::Equals` 操作数顺序见[产品入口](knowledge://clouds/aliyun/products/cas/cas.md)“关键边界”，参数元数据仅在调用方要求时再查。

## 易错与证据边界

- 域名与证书额度、联系人有效性、域名验证与签发结果属服务端流程，离线核对不能替代，也不证明账号权限或部署生效。
- 只涉及创建输入与输出引用、未要求替换更新/退役/元数据时，入口与本页已足够。未确认字段以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-sslcertificate)与 ROS 资源目录为准，查不到保持未知、不补造字段，也不把 `Order`/`Certificate` 字段约束当作本资源依据。
