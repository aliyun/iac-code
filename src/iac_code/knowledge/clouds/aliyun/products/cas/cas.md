# SSL 证书（CAS）

阿里云 SSL 证书（SSL Certificates，产品代码 `cas`）用于 SSL/TLS 证书的申请、签发、上传与统一管理，为 HTTPS 站点和云产品提供证书来源。原生 ROS 中常用两条相互独立的路径：`ALIYUN::CAS::Order` 向 CA 下单申请新证书，`ALIYUN::CAS::Certificate` 把已有证书的 PEM 内容与私钥上传纳管。CAS 还有其他资源类型，以官方 ROS 资源目录为准，本页场景不构成产品全局限制；未核实的字段不凭字段名推断。

## 核心选型：申请新证书还是上传已有证书

- **需要新签发证书**：选择 `ALIYUN::CAS::Order`。该资源向 CA 下单，用 `CertBrand` 与 `CertType` 表达证书品牌和验证等级，域名数量、服务时长与增值服务按需求配置。字段取值、输出边界和条件化核对见[申请新证书](knowledge://clouds/aliyun/products/cas/certificate-order.md)，字段约束以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-order)为准。
- **已持有证书内容与私钥（PEM）、只需纳入统一管理**：选择 `ALIYUN::CAS::Certificate`。该资源上传既有材料，不发起签发；`Cert`、`Key` 必须使用 PEM 编码，`Name` 在同一用户下不可重复，已核实输出为 `CertId`。输入、复用、敏感参数与条件化创建见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)，依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-certificate#concept-xsc-jmm-4fb)。
- **两条路径相互独立**：`Certificate` 的 `Cert`、`Key`、`Name` 来自调用方，不来自 `Order` 的返回值；官方定义未确认两者之间的直接属性依赖，不得臆造跨资源 `Fn::GetAtt`。可在同一模板并列声明；确需执行顺序时用 `DependsOn` 或已确认的引用关系表达。
- **复用还是同栈创建**：已有纳管证书能满足下游需求时，优先复用其 `CertId`，避免重复上传和名称冲突；只有需要新的证书材料随栈生命周期管理时，才在栈内创建上传资源。

## 关键边界

- 每个资源显式声明 `Properties`，属性为平级字段；只填写业务需要的必填或条件必填属性，可选能力不主动补齐默认值。
- 证书内容与私钥属敏感数据：由调用方经参数注入、不在模板中硬编码，私钥参数使用 `NoEcho: true` 防回显（处理细节见上传专题）。
- `ALIYUN::CAS::Certificate` 的 `Cert`、`Key`、`Name`、`Lang`、`SourceIp` 全部不允许更新：续期换发或更换证书材料不能按原地更新处理，复用还是新建迁移、旧证书保护见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)的“到期换发与更换证书材料”一节。
- 枚举、范围和输出属性以对应资源官方定义为准，逐字核对大小写与空格（如 `Digicert pro`）；`Order` 的输出属性名未经确认前不得写入 `Fn::GetAtt`，`Certificate` 目前仅核实 `CertId`。
- 按环境跳过创建时，用资源级 `Condition` 控制整个资源，并让依赖该资源输出的 Outputs 使用同一条件；不能用省略必填属性表达跳过。
- 摘要截断、未列出或版本存在差异的字段，先读对应专题，再按[官方 schema 查询与离线回退](knowledge://clouds/aliyun/products/cas/certificate-upload.md)处理；仍无法确认时保持未知，不得推断。
- 本页字段约束仅适用于 CAS 资源；编辑含其他产品的模板时，不得据此删除或改写其他产品的既有资源。

## 相关导航

- [产品知识导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：模板结构、条件部署、`DependsOn`、输出 `Label`
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：`AssociationProperty`、`NoEcho`、`Label`、参数分组
