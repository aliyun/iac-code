# SSL 证书（CAS）

阿里云 SSL 证书（SSL Certificates，产品代码 cas）用于 SSL/TLS 证书的申请、签发、上传与统一管理，为 HTTPS 站点与云产品提供证书来源。ROS 常用三条独立路径：`ALIYUN::CAS::Order` 向 CA 下单申请新证书，`ALIYUN::CAS::SslCertificate` 按域名列表直接创建新证书，`ALIYUN::CAS::Certificate` 上传已有证书并纳管。先在本页选定路径。单资源上传或单资源新建证书且本页已列全所需字段时，直接用本页结论完成模板与离线核对，不读专题、通用 ROS 页或官方页；仅多环境上传或复用、新建证书条件化创建、草稿/部署排查、订单细节或字段未确认时，才按下文读对应专题。

## 资源选型与依赖

- **需要向 CA 下单购买新证书**：使用 `ALIYUN::CAS::Order`，适用于尚无证书内容、按品牌/数量/时长下单的场景；品牌、枚举、时长、增值服务与输出边界见[申请新证书（证书订单）](knowledge://clouds/aliyun/products/cas/certificate-order.md)，依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-order)。
- **需要按域名列表直接创建新证书**：使用 `ALIYUN::CAS::SslCertificate`，由栈新建证书并绑定域名列表，不是只读查询；官方属性表已列属性均为可选（无无条件必填项），`Domains` 为 List，经参数传入时用 `Json` 参数。判据：逐个条件为真的创建分支解析实际取值，提供 `Domains` 时实际列表须为 1–5 项、`DomainType` 仅限 `one`/`multiple`/`all`，超限或枚举外取值不得放行，不得套用订单路径的域名数量上限，类型与列表长度的组合约束待官方核对。单资源、无环境条件分支且本页已列全所需字段与输出时按本页结论直接作答；条件化配置、参数绑定与类型、条件复用、输出与创建失败排查见[创建 SSL 证书的配置与排查](knowledge://clouds/aliyun/products/cas/certificate-creation.md)，依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-sslcertificate)。
- **已持有 PEM 证书内容与私钥，只需纳入统一管理**：使用 `ALIYUN::CAS::Certificate`。它是创建型资源，由栈新建纳管记录，不是只读查询；`Cert`、`Key`、`Name` 必填且均为 String，`Cert`/`Key` 须 PEM，`Lang`、`SourceIp` 可选且均为 String，五项属性均不允许更新，`Name` 同账号唯一，唯一输出为 `CertId`，依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-certificate#concept-xsc-jmm-4fb)。输入参数逐项绑定与命名核对见[证书配置与故障排查](knowledge://clouds/aliyun/products/cas/certificate-troubleshooting.md)。更换内容、私钥或名称须新建纳管记录并更新引用。
- **同账号多环境上传或复用**：先按证书材料、账号内同名占用与复用目标判定分支和名称，再设计条件、输出与下游取值；顺序与哪些判断可直接作答见[多环境前置检查与查阅路径](knowledge://clouds/aliyun/products/cas/certificate-upload.md#多环境前置检查与查阅路径)。判据：`Lang` 与 `SourceIp` 是可选且不可更新的请求元数据，分别只描述请求/接收消息语言与请求来源 IP；无调用方明确要求时可省略，它们不是访问白名单、部署范围或生效开关，详见[可选请求元数据与证书生效条件的边界](knowledge://clouds/aliyun/products/cas/certificate-upload.md#可选请求元数据与证书生效条件的边界)。
- **配置或部署失败按路径分诊**：上传纳管（`Certificate`）的草稿未解析、参数误绑定、条件错位、输出缺失或运行期失败，读[证书配置与故障排查](knowledge://clouds/aliyun/products/cas/certificate-troubleshooting.md)；新建证书（`SslCertificate`）的草稿未解析、分支放行、域名超限、枚举外类型与创建失败定位，读[创建 SSL 证书的配置与排查](knowledge://clouds/aliyun/products/cas/certificate-creation.md)。“复用现有条件”指沿用模板中已声明的 `Conditions` 条件名，不是复用已有证书，勿因此改读上传专题。单资源草稿修复读完对应专题即可，不必再读其他专题或通用 ROS 页；仅多环境上传分支或名称未定时先完成上一条前置判定。
- **路径独立**：三条路径的输入各自来自调用方或本资源属性，官方未确认跨资源直接属性依赖，不得臆造跨资源 `Fn::GetAtt`（如把 `Order` 输出当 `Certificate` 或 `SslCertificate` 输入）；同模板可并列声明，需要顺序时用 `DependsOn` 或引用关系表达。

## 关键约束与查询顺序

按决策先后执行，避免逐字段重复查询：

1. **先采用已核实结论**：本页和所选专题已核实的必填性、类型、不可更新、账号级同名约束、可选请求元数据语义与输出直接采用；所需字段全部命中时，先完成模板与离线核对，与记忆冲突时以本页结论为准；已核实字段不触发 `GetResourceType` 或官方页抓取，也不在读专题时并行“再确认”。`CertId` 是 `Certificate` 唯一 `Fn::GetAtt` 输出；`SslCertificate` 输出 `CertificateId`（证书ID）与 `OrderId`（订单ID），要“订单 ID”即取 `OrderId`；记法分工见[证书ID命名易混边界](knowledge://clouds/aliyun/products/cas/certificate-troubleshooting.md#证书ID命名易混边界)。
2. **选定路径后只读对应专题**：按上文选型读对应专题，多路径涉及才读多个；单资源场景读完对应专题即可作答，不并行读其他专题“再确认”。证书内容与私钥属敏感数据，一律经调用方参数注入、不硬编码；防回显取舍见[上传并纳管已有证书“资源输入与敏感信息”](knowledge://clouds/aliyun/products/cas/certificate-upload.md#资源输入与敏感信息)。
3. **仅未确认字段做一次定向查询**：本页与专题未列或标注未确认的字段、约束或输出，优先用对应资源的官方资源定义（[Certificate](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-certificate#concept-xsc-jmm-4fb)、[Order](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-order)、[SslCertificate](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-sslcertificate)）或 ROS `GetResourceType` 核对同一资源；同一资源未确认项合并为一次查询，元数据工具与官方页属同一条查询链：临时不可用时整链最多两次尝试（首次＋一次原样重试），仍失败即停链，不再换工具或换 URL 复核已核实字段，工具侧“稍后重试”提示不提高该上限；仍无法确认时如实标注，不得猜测，也不得把不可用当作字段不受支持。
4. **通用 ROS 页仅在缺口时读**：CAS 专题已覆盖条件化创建、`Fn::If`、条件输出、`DependsOn` 并列、参数绑定与命名、域名上限与枚举核对、无默认值表达必填与 `NoEcho` 取舍，及调用方限定字段集合时不补输出 `Label`/分组（见创建专题）；仅嵌套栈、复杂条件函数，或调用方明确要求 `Label`/分组等专题未覆盖的通用规则才读[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)或[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
5. **属性取舍**：只填写必填或调用方明确要求的项，调用方明确指定的参数名、绑定与引用表达式逐字保留；调用方以文字指定的模式、版本或规格须写入对应 ROS 属性，即使等于服务默认值。CAS 字段约束仅适用于 CAS 资源，不得据此改写其他产品资源。

## 相关导航

- [产品知识导航](knowledge://clouds/aliyun/products/index.md)
