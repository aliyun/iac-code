# 申请购买新证书（ALIYUN::CAS::Order）

返回 [SSL 证书（CAS）产品入口](knowledge://clouds/aliyun/products/cas/cas.md)。

尚无可用证书、需要向 CA 新签发时，用 `ALIYUN::CAS::Order` 下单申请；已持有证书内容与私钥、只需上传纳管时改用 `ALIYUN::CAS::Certificate`，见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)。官方定义：[ALIYUN::CAS::Order](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-order)。

## 选择品牌与验证类型

下单必须确定 CA 品牌 `CertBrand` 与验证类型 `CertType`（`DV`、`OV`、`EV`）。品牌取值须逐字填写（含大小写与空格）：`Rapid`、`Globalsign`、`vTrus`、`Wosign`、`Digicert`、`Digicert pro`、`Geotrust`、`CFCA`；注意 `Digicert pro` 含空格，拼写与官方枚举不符即无效，完整枚举以[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-order)为准。这两项可写字面枚举值；经参数提供时，参数如设置 `AllowedValues`，须与资源官方枚举一致。

## 域名覆盖与服务时长

- 域名覆盖由 `DomainType` 与 `DomainCnt`（1–500）共同决定。`DomainType` 取值：`one`＝单域名、`multiple`＝多域名、`all`＝混合域名（见[官方资源页](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-cas-order)）；与 `DomainCnt` 的组合约束（单域名/通配符/多域名搭配规则）以官方资源页或 ROS `GetResourceType` 为准，不得凭字段名推断。
- `Period` 为证书购买时长（单位：年），范围 1–3，是下单规格而非签发有效期承诺；实际签发有效期受 CA 政策影响，涉及有效期承诺时先核对官方资源页与 CA 政策。

## 配套服务

`Service` 决定是否开通配套服务：`NoNeed`＝不申请任何服务，`ExpeditedProduct`＝请求协助服务。其余取值的语义以官方资源页为准，启用前查询官方 schema 确认，不得凭枚举名推断含义。

## 输出与易错边界

- 官方资源页的返回值一节明确 `Fn::GetAtt` 无可用输出属性，不得为 `Order` 编写任何 `Fn::GetAtt` 属性名；确需把签发结果传给下游资源时，先经 ROS `GetResourceType` 或官方资源页重新确认，不得臆造属性名或语义。因此下游需要在创建期即可引用证书 ID 的环境应改走沿用既有证书或上传纳管，条件化选路见[按环境启用证书资源·选型前置判定与查阅路径](knowledge://clouds/aliyun/products/cas/certificate-conditions.md)。
- `Ref` 引用已声明的 `Order` 资源在结构上合法（通用 ROS 规则），但返回的主标识语义官方文档未说明。
- 官方资源页的 JSON 示例声明的是另一种资源类型 `ALIYUN::CAS::SslCertificate`（同页 YAML 示例才是 `ALIYUN::CAS::Order`），示例输出的 `CertificateId`、`OrderId` 属于该示例资源，不是 `ALIYUN::CAS::Order` 的输出属性，不得照抄到 `Order` 上。判断某类型可用输出，以该类型自身资源页的返回值一节或 ROS `GetResourceType` 为准（[官方资源页](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-cas-order)）。
- 下单成功不等于证书已签发或可部署；签发流程、库存与账号权限只能在服务端实际执行时确认。
