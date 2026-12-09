# SSL 证书（CAS）

阿里云 SSL 证书（SSL Certificates，产品代码 cas）用于申请、签发、上传和统一管理 SSL/TLS 证书，为网站与云上服务启用 HTTPS。ROS 提供两条相互独立的资源路径：把已有证书上传纳管（`ALIYUN::CAS::Certificate`），或向 CA 申请购买新证书（`ALIYUN::CAS::Order`）。

## 核心选型

- 已持有证书内容与私钥（PEM）、只需云上统一管理：用 `ALIYUN::CAS::Certificate`，必填 `Cert`、`Key`、`Name`，输出 `CertId`。输入约束、命名冲突、私钥保护与复用决策见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)，官方定义见 [ALIYUN::CAS::Certificate](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-certificate#concept-xsc-jmm-4fb)。
- 需要新签发证书：用 `ALIYUN::CAS::Order` 下单，必填 `CertBrand`（品牌）、`CertType`（验证类型）。品牌枚举、域名数量、服务时长与配套服务见[申请购买新证书](knowledge://clouds/aliyun/products/cas/certificate-order.md)，官方定义见 [ALIYUN::CAS::Order](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-order)。
- 两条路径互不依赖：`Certificate` 的输入由调用方参数提供，不来自 `Order` 的返回值；官方文档未定义两者间的直接属性依赖，不得臆造跨资源 `Fn::GetAtt`（如让 `Certificate` 引用 `Order` 的输出）。可在同一模板并列声明，组合完成“申请新证书 + 统一纳管”；无依赖时可并行创建，需要执行顺序时用 `DependsOn` 或引用关系表达。
- CAS 的 ROS 资源目录不止上述两种类型，其他资源以官方 ROS 资源目录为准。

## 关键约束

- 两种资源的属性均为 `Properties` 下的平级字段，无嵌套配置对象；不得凭 API/SDK 参数名推断 ROS 层级。
- 可选能力仅在有明确需求时启用，不主动补齐默认值；各资源的必填与可选边界、取值约束见对应专题与官方资源页。需求明确指定的规格应显式写入对应属性，即使与服务默认值相同，避免默认值调整引起意外变更。

## 操作决策

- 按环境开关条件化创建证书资源、条件与输出保持一致、参数 `AssociationProperty` 的取舍：见[按环境启用证书资源](knowledge://clouds/aliyun/products/cas/certificate-conditions.md)。
- 字段与取值以官方为准：本入口与专题未覆盖或标注未确认的字段，用 ROS `GetResourceType` 或官方资源页核对；仍无法确认的如实标注未确认，不得猜测或编造。
- 文档或 schema 查询瞬时失败不代表 API 不受支持或产品能力缺失：稍后重试同一查询，仍失败则改用已核实的官方资料与已知官方 URL 完成模板，不得据此编造字段。

## 共享规范

- [产品知识导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：模板结构、条件部署、`DependsOn`、输出 `Label` 要求
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：`AssociationProperty`、`NoEcho`、`Label`、参数分组
