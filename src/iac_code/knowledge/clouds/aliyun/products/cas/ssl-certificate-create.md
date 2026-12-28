# 创建 SSL 证书（ALIYUN::CAS::SslCertificate）

通过 ROS 提交证书申请，按[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-sslcertificate)选择品牌、验证等级和域名规格。

## 申请条件

- 订单的 `DomainCnt`、`Period`、`Service` 和上传证书的 `Cert`、`Key`、`Name` 不适用于此资源。
- CA 可通过邮件或电话核实联系人。DNS 验证需添加 TXT 记录，提交后在证书服务中确认签发结果。
- ROS 属性表将各项列为可选且不可更新。申请时按实际规格和验证要求填写，修改域名、CSR 或规格需重新申请。

## 品牌与验证级别

- `CertBrand`：`Rapid`、`Globalsign`、`vTrus`、`Wosign`、`Digicert`、`Digicert pro`、`Geotrust`、`CFCA`；`Digicert pro` 含空格且大小写敏感。中文表描述写作“SSL证书名称”，取值仍是品牌枚举，勿与 `Certificate` 的 `Name` 混用。
- `CertType`：`DV`、`OV`、`EV`，按验证等级选择；`Order` 同名必填属性是订单资源输入结论，不套用到创建路径。
- 参数的 `AllowedValues` 只列用户指定的合法值，保留大小写与空格。
- 条件切换品牌或验证等级时，按[资源与输出条件](knowledge://clouds/aliyun/products/cas/cas.md)对齐实际创建分支。
- `CertBrand`、`CertType`、`DomainType` 应同时提供或同时省略，具体组合按证书规格确认。

## CSR 来源

- 自备 CSR 时，将 OpenSSL 或 Keytool 生成的文件内容作为 String 传给 `Csr`。支持 ECC 或 RSA，RSA 至少 2048 位。
- 由服务自动生成时省略 `Csr`，不要填空串或 `null`。

## 规格与域名

按官方规格描述核对 `ProductCode`、`Domains` 和 `DomainType`。常见组合如下。

- 通配符：`symantec-dv-1-starter`（DigiCert DV）、`symantec-ov-w-personal`（DigiCert OV）、`geotrust-dv-w-starter`（GeoTrust DV）。
- 单域名：`symantec-ov-1-personal`（DigiCert OV）、`geotrust-dv-1-starter`（GeoTrust DV）。
- `symantec-dv-1-starter` 含 `1`，但官方描述为 DigiCert DV 通配符域名证书；规格代码命名不作判据。`DomainType: all` 官方释义为混合域名，不是通配符；通配符由域名形态与规格描述表达。
- 各条件分支的域名形态不同时，分别核对规格，必要时拆分参数。

## 其他会影响配置的输入

- `Domains`（List）：绑定域名列表，schema 约束 `Length: Max 5, Min 1`，一次最多 5 个、至少 1 个；单域名申请也用列表传入。支持单域名与通配符域名（描述截断，完整格式查官方页）。
- `DomainType` 可选 `one`（单域名）、`multiple`（多域名）、`all`（混合域名）。
- 中国站测试证书可选 `digicert-free-1-free`（默认，3 个月）或 `symantec-free-1-free`（pro，12 个月）。
- `CompanyName`：官方注记仅适用于申请 OV 证书（完整适用条件截断），其他等级不要凭字段名补填。
- `ValidateType`：已核实 AllowedValues `DNS`、`FILE`；DNS 为添加 TXT 记录验证域名所有权（描述截断），`FILE` 的具体操作查官方页。验证方式决定需要哪种域名控制权，属选型条件。
- `Email`、`Phone` 和 `Username` 用于联系申请人。

## 输出与下游引用

- `CertificateId` 为证书 ID，`OrderId` 为订单 ID。
- 用 `{"Fn::GetAtt": ["<证书逻辑ID>", "OrderId"]}` 取订单 ID。证书 ID 同理。
