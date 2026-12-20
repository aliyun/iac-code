# SSL 证书（CAS）

阿里云 SSL 证书（SSL Certificates，产品代码 `cas`）用于 SSL/TLS 证书的申请、签发、上传与统一管理，为 HTTPS 站点和云产品提供证书来源。已核实三条原生 ROS 路径：`ALIYUN::CAS::SslCertificate` 由栈提交证书申请并创建证书，`ALIYUN::CAS::Order` 向 CA 下单申请新证书，`ALIYUN::CAS::Certificate` 上传已有 PEM 证书与私钥纳管；三者输入与输出独立，其他类型以官方 ROS 资源目录为准。

本页负责选型、通用条件与输出规则；查证顺序为先本页选型与「关键边界」，再按资源读同产品专题，已核实结论直接使用，官方页仅补未核实字段。已指定 `SslCertificate` 且只需创建与输出时，读本页与[创建 SSL 证书](knowledge://clouds/aliyun/products/cas/ssl-certificate-create.md)即可定稿，不因同名 `CertBrand`/`CertType` 另读下单专题；`Order` 的订单枚举与 `Certificate` 的上传、迁移与参数元数据仅在需要对应路径或字段时读取专题。

## 核心选型

- **由栈创建证书（提交申请信息）** → `ALIYUN::CAS::SslCertificate`：创建型资源、不是只读查询；输入面向申请信息（品牌/验证等级、域名、规格、联系人、验证方式、可选 CSR），无 `Cert`/`Key`，不接收 PEM 上传材料。品牌/验证等级按[创建 SSL 证书](knowledge://clouds/aliyun/products/cas/ssl-certificate-create.md)已核实枚举取值，不套用下单路径必填结论；已核实输出 `CertificateId`、`OrderId`（[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-sslcertificate)），按调用方指定目标逐字取用。
- **需要新签发证书、按订单规格与服务时长下单** → `ALIYUN::CAS::Order`：必填 `CertBrand`、`CertType` 决定 CA 品牌与验证等级；域名数量、服务时长与增值服务按需配置；输出属性名未核实，取属性前先确认。枚举见[申请新证书](knowledge://clouds/aliyun/products/cas/certificate-order.md)、[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-order)。
- **已持有 PEM 证书内容与私钥、只需纳管** → `ALIYUN::CAS::Certificate`：上传既有材料、不发起签发。必填 `Cert`、`Key`（PEM 编码）、`Name`（同账号不可重复）；可选 `Lang`、`SourceIp`，五项均为 String（[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-certificate#concept-xsc-jmm-4fb)）。唯一已核实输出 `CertId`，写法 `{"Fn::GetAtt": ["<证书逻辑ID>", "CertId"]}`，不以 `Ref` 资源自身替代（`Ref` 语义未核实）。迁移、替换更新与退役见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)。
- **路径独立**：不把 `Order` 的 `DomainCnt`、`Period`、`Service` 或 `Certificate` 的 `Cert`、`Key`、`Name` 当作 `SslCertificate` 输入；官方未确认跨资源属性依赖，不臆造跨资源 `Fn::GetAtt`。确需创建顺序用 `DependsOn`，它只表达顺序、不制造数据依赖。

## 关键边界

- 属性平级位于 `Properties` 下、无嵌套对象；只填必填/条件必填属性与调用方明确绑定的可选属性，不自动补默认值，必填性逐资源按官方定义核对。
- 证书内容、私钥与调用方要求保护的 Json 输入经参数注入、不硬编码，敏感参数设 `NoEcho: true` 防回显。参数必填性由 `Default` 的有无表达：无默认值即报错，“必填参数”＝省略 `Default`，不是 `Required: true`（[后者仅前端展示、不影响验证](https://help.aliyun.com/zh/ros/user-guide/overview-10)）；`Description`、`Label`、`AssociationProperty` 等元数据仅调用方明确要求且有已核实取值时添加，详细取舍见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)，仅在需要参数元数据时读取。
- Outputs 只有 `Value` 必需，`Description`、`Label`、`Condition` 均为可选（[官方 Outputs 语法](https://help.aliyun.com/zh/ros/user-guide/outputs)）；调用方限定只用指定字段、不加元数据时省略展示字段。
- 按环境跳过创建用资源级 `Condition`，依赖其输出的 Outputs 挂同一条件，避免条件为假时引用未创建资源；不能省略必填属性表达跳过。开关参数为 String，`AllowedValues` 列出各环境值；最短条件：`"Conditions": {"<条件名>": {"Fn::Equals": [{"Ref": "<开关参数>"}, "<环境值>"]}}`，操作数顺序为先 `Ref` 开关参数、后环境值；调用方要求为每个环境值声明条件时逐项声明（即使暂无资源引用）。
- 调用方明确指定的逻辑 ID、参数名、绑定、条件名与函数写法优先于本页示例：逐资源核对绑定与下游引用，不误用另一资源的输入；除官方必填属性外，不新增调用方未要求的参数、条件或分支资源。参数命名与逻辑 ID 拼接属调用方约定，不跨产品检索。
- 已核实约束可直接用于模板判断；取值与输出名须与官方定义逐字一致（大小写、空格、全半角），未确认的输出名不写入 `Fn::GetAtt`；未确认字段查不到保持未知、不推断。
- 本页约束仅适用于 CAS 资源，不改写其他产品的既有资源。

## 相关导航

产品内按需：[创建 SSL 证书](knowledge://clouds/aliyun/products/cas/ssl-certificate-create.md) · [申请新证书](knowledge://clouds/aliyun/products/cas/certificate-order.md) · [上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)。参数、条件与 Outputs 的常用判断已在「关键边界」闭环；仅当出现本页未覆盖的通用结构或参数元数据字段时，再查 ROS 官方模板文档。
