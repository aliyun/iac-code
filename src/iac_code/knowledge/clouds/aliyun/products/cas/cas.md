# SSL 证书（CAS）

阿里云 SSL 证书（SSL Certificates，产品代码 cas）用于 SSL/TLS 证书的申请、签发、上传与统一管理，为 HTTPS 站点与云产品提供证书来源。ROS 三条路径互不替代：`ALIYUN::CAS::Order` 向 CA 下单，`ALIYUN::CAS::SslCertificate` 按域名列表新建证书，`ALIYUN::CAS::Certificate` 上传已有证书并纳管。

**查阅规则**：先定路径；本页已列事实直接采用，仅命中资源说明括号内的缺口时读对应专题，一次只读命中页。未指定规格、模式或条件的单资源创建/上传，按本页必填性结论直接作答，不另读专题或官方页；专题“待官方核对”只约束所在字段或分支，不为已核实字段全库检索。

## 资源选型与依赖

- **`ALIYUN::CAS::Order`：尚无证书内容，按品牌、数量与时长向 CA 下单购买**。必填 `CertBrand`、`CertType`，取值逐字匹配官方枚举；`DomainCnt` 1–500 只适用本路径；官方未列出可用输出属性，写入 `Fn::GetAtt` 前须先核对。（品牌枚举、时长与增值服务读[申请新证书（证书订单）](knowledge://clouds/aliyun/products/cas/certificate-order.md)）依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-order)。
- **`ALIYUN::CAS::SslCertificate`：按域名列表直接新建证书**。创建型资源，由栈新建并绑定域名，不是只读查询。属性均可选；`Domains` 为 List（1–5 项），经参数传入用 `Json`，不套用订单路径上限。已核实输出 `CertificateId`（证书ID）、`OrderId`（订单ID），经 `Fn::GetAtt` 取值。测试规格判据：条件为真的分支先核对站点与所需测试规格，默认 `digicert-free-1-free` 为 3 个月个人测试免费版，12 个月个人测试 pro 须显式传 `symantec-free-1-free`，二者均仅中国站，不据此推断签发结果；分支细则见[测试规格分支选择](knowledge://clouds/aliyun/products/cas/certificate-creation.md#测试规格分支选择)。（新写条件分支、按分支解析域名数/枚举、生产/商用规格、创建失败或本页未列字段才读[创建 SSL 证书的配置与排查](knowledge://clouds/aliyun/products/cas/certificate-creation.md)；复用现有条件、参数类型、绑定与输出本页已列全）依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-sslcertificate)。
- **`ALIYUN::CAS::Certificate`：已持有 PEM 证书与私钥，只需纳入统一管理**。创建型资源，由栈新建纳管记录，不是只读查询。`Cert`、`Key`、`Name` 必填且均为 String，`Cert`/`Key` 须 PEM；五项属性均不允许更新，`Name` 同账号唯一（账号级，不按栈或环境隔离），唯一输出 `CertId`；更换内容、私钥或名称须新建纳管记录并更新引用。`Lang`/`SourceIp` 只是可选请求元数据，不是访问白名单、部署范围或生效开关，无明确要求可省略，语义边界见[可选请求元数据与证书生效条件的边界](knowledge://clouds/aliyun/products/cas/certificate-upload.md#可选请求元数据与证书生效条件的边界)。（多环境上传或复用、分支与名称未定读[多环境前置检查与查阅路径](knowledge://clouds/aliyun/products/cas/certificate-upload.md#多环境前置检查与查阅路径)；草稿误绑定、条件错位与上传失败读[证书配置与故障排查](knowledge://clouds/aliyun/products/cas/certificate-troubleshooting.md)）依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-certificate#concept-xsc-jmm-4fb)。
- **路径独立**：三条路径输入各自来自调用方或本资源属性，官方未确认跨资源属性依赖，不得臆造跨资源 `Fn::GetAtt`（如把 `Order` 输出当另两条路径输入）；同模板可并列声明，需要顺序用 `DependsOn` 或引用关系。“复用现有条件”指沿用已声明的 `Conditions` 条件名，不是复用已有证书，不因此改读上传专题；资源与输出挂同一启用条件，条件为假时下游不得无条件 `Fn::GetAtt`/`Ref` 该资源。

## 关键约束与查询顺序

1. **已核实结论直接采用**：本页与所选专题的必填性、类型、不可更新、账号级同名约束与输出即为准，不触发 `GetResourceType` 或官方页抓取。证书 ID 记法分工见[证书ID命名易混边界](knowledge://clouds/aliyun/products/cas/certificate-troubleshooting.md#证书ID命名易混边界)。
2. **未确认项合并一次定向查询**：本页与专题未列或标注待核对的字段，用对应资源的“依据”链接或 ROS `GetResourceType` 核对，同资源合并为一次；官方页抓取或文档搜索失败时不重复同一请求，已有核实结论继续用，仍无法确认时如实标注，不猜测，也不把不可用当作字段不受支持。
3. **通用 ROS 页仅在缺口时读**：CAS 专题已覆盖条件化创建、`Fn::If`、条件输出、`DependsOn`、参数绑定、域名上限与枚举、无默认值表达必填、`NoEcho` 与限定字段集合；仅嵌套栈、复杂条件函数或专题未覆盖的规则才读[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)或[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
4. **属性取舍与草稿修复**：只填必填或调用方明确要求的项；调用方指定的逻辑 ID、参数名、绑定与引用表达式逐字保留；以文字指定的模式、版本或规格须写入对应 ROS 属性，即使等于服务默认值。未解析参数 `Type` 随所引属性类型（对象及列表 `Json`、整数 `Number`、字符串 `String`）；业务属性绑定调用方为该内容提供的参数，开关参数只作条件操作数，不得充当域名或证书内容来源。CAS 不规定模板参数名，未明确绑定时按调用方参数清单与既有约定核对。参数元信息只写调用方明确要求的键（如 `NoEcho`），既有键原样保留；调用方限定字段集合时不补 `Label`/分组/`AssociationProperty`。证书内容与私钥经参数注入、不硬编码；上传路径的防回显取舍见[资源输入与敏感信息](knowledge://clouds/aliyun/products/cas/certificate-upload.md#资源输入与敏感信息)。CAS 字段约束只适用于 CAS 资源。

## 相关导航

- [产品知识导航](knowledge://clouds/aliyun/products/index.md)
