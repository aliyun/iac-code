# 创建 SSL 证书的配置与排查（ALIYUN::CAS::SslCertificate）

产品入口：[SSL 证书（CAS）](knowledge://clouds/aliyun/products/cas/cas.md)。本专题覆盖 `ALIYUN::CAS::SslCertificate` 的选型、条件化创建、常见配置故障与创建失败分层定位。它由栈创建（申请）证书并绑定域名列表，是创建型资源，不能只查不建；已持有 PEM 证书与私钥只需纳管时改用[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)，按品牌、数量、时长与增值服务下单时读[申请新证书（证书订单）](knowledge://clouds/aliyun/products/cas/certificate-order.md)。三条路径独立，上限、必填与输出不得互相套用。本页结论依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-sslcertificate)；标注待官方核对的项不作为已证实约束。

## 何时采用与依赖

- 需要在模板中直接给定域名列表创建证书、条目数 1–5：本路径已核实支持，`Domains` 直接传域名列表（单域名申请也传 1 个域名），已核实输出 `CertificateId` 与 `OrderId` 可供下游引用。
- 与 `ALIYUN::CAS::Order` 的分工：`Order` 是订单下单路径，必填 `CertBrand`/`CertType`，域名规模用数量 `DomainCnt`（1–500）表达，输出属性名在离线摘要中未确认；本路径按域名列表创建，属性均可选。调用方明确指定资源类型时按其指定，未指定时按上述已核实差异选择；官方未给出两条新签发路径的完整选型对照，不臆造互换规则。
- 按需依赖调用方输入：域名清单、联系人 `Email`/`Phone`/`Username`（CA 经邮箱发验证邮件、经电话确认申请信息，`Username` 省略时使用最近添加的联系人）；`CompanyName` 官方注记明确仅适用于申请 OV 证书，DV/EV 分支不为“补齐”而传值，注记后续条件截断、其余适用条件待官方核对。`Csr` 可省略，省略时由 SSL 证书服务自动创建 CSR；自带 CSR 须 RSA（密钥长度不小于 2048）或 ECC 算法。域名所有权验证与签发在创建后进行，额度与联系人须另行核对，见下文“创建失败的分层定位与重试”。

## 影响选型与放行的属性约束

只列会改变设计或排查结论的项，完整属性表见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-sslcertificate)：

- **无无条件必填属性**：官方属性表已列属性均为可选；调用方要求“按资源定义补齐全部必填属性”时，先采用本条已核实结论，没有无条件必填项即不补可选属性，也不因此重新联网验证。不要为“补齐必填”迁移 `Order` 的 `CertBrand`/`CertType`；不添加调用方未要求的可选属性，明确要求的项才传值。
- `Domains`：List，可选，不可更新；最多指定 5 个域名，schema 摘要 `Length` 为 Min 1、Max 5，按列表条目数核对须在 1–5，空列表不满足 Min 1，超过 5 个即超限；支持单域名与通配符域名（官方示例截断，完整要求见官方页）。
- `DomainType`：String，可选，不可更新；枚举 `one`＝单域名、`multiple`＝多域名、`all`＝混合域名，取值逐字匹配，枚举外写法无效。
- `CertBrand`/`CertType`：可选，不可更新；已核实取值分别为 `Rapid`、`Globalsign`、`vTrus`、`Wosign`、`Digicert`、`Digicert pro`、`Geotrust`、`CFCA` 与 `DV`、`OV`、`EV`，完整枚举以官方页为准。官方注记提示 `CertType`、`DomainType`、`CertBrand` 存在联合指定规则，但摘录截断，规则内容待官方核对；其他部署模式的条件必选项同样按官方定义核对。
- `ProductCode`：证书规格，可选；默认 `digicert-free-1-free` 为 3 个月个人测试证书（免费版，仅中国站），另有 `symantec-free-1-free`（12 个月个人测试 pro，仅中国站）等常见示例。生产、商用或多域名分支须显式核对规格与域名类型/数量的匹配，不得依赖默认值或把示例当完整白名单；规格代码字面不代表域名形态（官方描述 `symantec-dv-1-starter` 为 DV 通配符域名证书、`symantec-ov-1-personal` 为 OV 单域名证书），完整取值与匹配规则摘录截断，待官方核对。
- `ValidateType`：域名所有权验证方式，已核实枚举 `DNS`、`FILE`；`DNS` 为添加 TXT 记录验证，`FILE` 的具体操作摘录未给出，待官方核对。
- 官方属性表已列出的属性均不允许更新：条件为真才创建；变更域名、类型或规格须新建证书资源并更新下游引用，不能原地更新。

## 条件化创建的排查顺序

适用于同一模板按环境开关条件化创建新证书，如生产分支绑定多域名、测试分支单域名。按顺序离线核对，已核实的上限、枚举、输出与绑定直接采用，不为这些字段另查官方页或 `GetResourceType`；本节已含本路径所需的条件写法，不必为通用开关机制另读上传专题，只有复用已纳管证书 ID 的分支才读[上传并纳管已有证书“条件化创建与复用取值”](knowledge://clouds/aliyun/products/cas/certificate-upload.md#条件化创建与复用取值)（其 `CertId` 与既有 ID 复用写法不适用于本资源）。依据官方[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)、[Fn::If](https://help.aliyun.com/zh/ros/user-guide/function-if)与[Outputs](https://help.aliyun.com/zh/ros/user-guide/outputs)：String 开关参数设 `AllowedValues`，`Conditions` 用 `Fn::Equals`［`Ref` 开关参数, 环境值］逐个环境值声明条件（要求逐项声明时无引用也写入）；资源挂 `Condition`，`Domains`（及按需 `DomainType`）用 `Fn::If`［条件名, 真值, 假值］按分支给出生产多域名列表与测试单域名列表或引用对应环境参数，真假两值分别按第 2、3 步核对；输出只取本资源 `CertificateId`/`OrderId`：

1. **定分支**：按开关实际取值对照 `Conditions`，确认哪个条件为真、本资源本次是否创建；资源与输出使用同一条件，调用方要求复用现有条件时沿用已声明的条件名，不新建等价条件。条件为假时输出与下游不得无条件 `Fn::GetAtt`/`Ref` 本资源。
2. **核对条件为真分支的域名条目数**：对每个可能为真的创建分支，解析实际域名取值——`Fn::If` 真/假值选中的列表、参数默认值与调用方实际传值——逐项计数，而不是只看参数声明或分支名称；提供列表时条目数须在 1–5，超过 5 个或解析后为空列表均不得放行，实际取值离线无法确定时向调用方确认或标为待核对，不默认满足上限；先收敛域名清单、拆分证书或经调用方确认改选其他路径，不能以订单路径可购买更多域名为由放行。
3. **核对域名类型枚举**：`DomainType` 只从 `one`、`multiple`、`all` 中选取；与第 2 步同样按分支解析实际取值（`Fn::If` 选中值或参数实际传值），不能只看参数声明；经参数提供且设置 `AllowedValues` 时须与官方枚举一致。枚举外类型即配置错误，不因分支为真而放行。
4. **组合约束待官方核对**：单域名/多域名/混合与列表长度的搭配规则（如 `one` 是否必须恰为 1 个、`multiple` 是否要求多于 1 个、通配符如何计入）官方摘录未证实，一律标注待官方核对，不得当作已证实校验去放行或拦截；涉及时按下方查询入口一次核对。
5. **核对输入绑定与参数类型**：草稿 `UNRESOLVED` 项按本路径补齐——资源 `Type` 用 `ALIYUN::CAS::SslCertificate`（创建型，不得换成只读查询型），参数 `Type` 按所引属性类型定；逐个资源列属性、调用方参数名、类型、实际参数键与下游引用的映射，核对调用方明确绑定、其余参数命名约定与下游引用，检查是否误用另一资源输入（常见是把开关参数当域名内容）。`Domains` 的业务内容只能来自调用方给定的域名列表（字面量、对应参数或 `Fn::If` 选中的列表），不得引用开关参数或其他资源输入；经参数提供时 List 对应输入参数用 `Json`（对象及列表用 `Json`，整数用 `Number`，字符串用 `String`），调用方明确指定参数类型或绑定表达式时逐字保留；开关参数只作条件操作数，不得充当业务内容。参数元信息（如 `NoEcho`）按调用方或安全要求执行，不凭用途推断补写；调用方限定字段集合或明确不附加元数据时，参数与输出只写要求的键（输出通常只有 `Value`），不补写共享规范的输出 `Label`/分组等元信息，也不为此读通用 ROS 页。
6. **核对输出属性**：本资源已核实输出为 `CertificateId`（证书ID）与 `OrderId`（订单ID），经 `Fn::GetAtt` 取值，中文描述直接对号、不为表述差异另查官方页；`Ref` 主标识语义未经官方确认；上传纳管资源 `ALIYUN::CAS::Certificate` 唯一输出是 `CertId`，`Order` 输出未确认。出现类型或输出错误时，按创建与只读查询/纳管资源各自的官方 schema 核对返回属性，不跨资源套属性名，也不把 `CertificateId` 记法一律当作非输出（分工见[证书ID命名易混边界](knowledge://clouds/aliyun/products/cas/certificate-troubleshooting.md#证书ID命名易混边界)）。

放行记录须分别给出：是否放行了超过 5 个域名的条件分支、是否使用了枚举外 `DomainType`、组合规则是否仍待官方核对；未确认组合规则不得写成已证实约束。

## 创建失败的分层定位与重试

先分清配置类与服务端类问题，再采取对应动作。

- **配置类（离线可判定）**：按上文排查顺序修正域名条目数、`DomainType` 枚举、`Domains` 绑定、资源与输出条件一致性、`Fn::GetAtt` 输出名。这些错误须改模板后再部署；重复创建同一模板、切换条件或改写属性名不会改变约束判定。
- **服务端类（离线查不出）**：按 `ValidateType` 核对域名所有权验证（`DNS` 为添加 TXT 记录，`FILE` 的具体操作待官方核对），核对证书额度与联系人，按 CSR 约束修正自带内容；`ProductCode` 规格与域名类型/数量的匹配判据待官方核对，不臆造。完成对应验证或修正后再重试；上述输入未改变前不重复同一创建操作。

## 易错边界

- 把 `Order` 的域名数量上限（1–500）、必填要求或输出假设套用到本路径，或把本路径的 5 个域名上限套回 `Order`，均无依据。
- 把单域名/多域名/混合与列表长度的组合规则、`CertType`/`DomainType`/`CertBrand` 的联合指定规则当成已证实约束；两者官方摘录均截断，待官方核对。
- 把 `Domains` 绑到开关参数、用 `CertId` 取本资源输出、原地更新不可更新属性，均无依据。
- 凭底层 API/SDK 参数名推断 ROS 属性层级或约束；属性均位于资源 `Properties` 下平级声明，无嵌套配置对象。
- 按品牌名推断 CA：官方中文取值说明把 `CertBrand` 的 `Rapid` 描述为 GeoTrust DV 型证书，其余取值为对应品牌证书；品牌与 `CertType` 验证等级的搭配按官方说明核对，不凭名称假设。
- 离线校验只核对模板可解析、引用目标合法、条件一致、域名条目数与枚举取值；不验证域名所有权、额度、CSR 有效性或签发结果。

## 未确认项的查询入口

本页未列字段、标注待官方核对的组合/联合规则与规格匹配，合并为一次[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-sslcertificate)或 ROS `GetResourceType` 查询，两者属同一条查询链；临时不可用按产品入口[关键约束与查询顺序](knowledge://clouds/aliyun/products/cas/cas.md)的尝试上限处理，仍无法确认时如实标注，不得猜测，也不得把不可用当作字段不受支持。通用条件函数与参数规范同样按该入口处理。
