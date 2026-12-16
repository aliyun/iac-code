# SSL 证书（CAS）

阿里云 SSL 证书（SSL Certificates，产品代码 cas）用于申请、签发、上传和统一管理 SSL/TLS 证书，为网站与云上服务启用 HTTPS。ROS 提供两条相互独立的资源路径：把已有证书上传纳管（`ALIYUN::CAS::Certificate`），或向 CA 申请购买新证书（`ALIYUN::CAS::Order`）。

## 核心选型

多环境按开关选路时，先判下游是否需要创建期即可用的证书 ID（需要则排除新购），再判复用既有证书、上传纳管或新购，最后组织条件与输出；逐步判据见[按环境启用证书资源·选型前置判定与查阅路径](knowledge://clouds/aliyun/products/cas/certificate-conditions.md)。

- `ALIYUN::CAS::Certificate`：已持有 PEM 证书内容与私钥、只需云上统一纳管时首次上传一组材料；创建即返回官方唯一 `Fn::GetAtt` 输出 `CertId`，下游可在创建期引用。`Name` 账号内唯一，全部属性不允许更新，续期或私钥轮换不能靠改参数原地生效，须沿用既有证书或以新名称新建。输入约束、参数绑定与命名、下游引用与条件化输出切换见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)，官方定义见 [ALIYUN::CAS::Certificate](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-certificate#concept-xsc-jmm-4fb)。
- `ALIYUN::CAS::Order`：需向 CA 新签发证书、且下游不要求创建期即可用的证书 ID 时下单，必填 `CertBrand`（品牌）、`CertType`（验证类型）；官方无可用 `Fn::GetAtt` 输出，下单不等于签发，创建期取不到可用证书 ID。品牌枚举、域名数量、服务时长、配套服务与输出边界见[申请购买新证书](knowledge://clouds/aliyun/products/cas/certificate-order.md)，官方定义见 [ALIYUN::CAS::Order](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-order)。
- 两条路径互不依赖：`Certificate` 纳管已有材料，不消费 `Order` 的返回值；官方文档未定义两者间的直接属性依赖，不得臆造跨资源 `Fn::GetAtt`。可在同一模板并列声明；无依赖时可并行创建，需要执行顺序时用 `DependsOn` 或引用关系表达。
- CAS 的 ROS 资源目录不止上述两种类型，其他资源以官方 ROS 资源目录为准。

## 关键约束

- 两种资源的属性均为 `Properties` 下的平级字段，无嵌套配置对象；不得凭 API/SDK 参数名推断 ROS 层级。
- 可选能力仅在有明确需求时启用，不主动补齐默认值；需求明确指定的规格应显式写入对应属性，即使与服务默认值相同，避免默认值调整引起意外变更。
- 模板字段范围以调用方明确约束为准：共享最佳实践的通用默认不得覆盖调用方明确约束，也不得当作必填字段额外添加。取舍结论见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)的「参数绑定、命名与元信息取舍」「输出与条件化引用」。

## 查阅路径

本页已列出全部专题入口，按场景直达，命中即停，不逐页通读。已附官方来源的必填集合、属性类型、允许更新与否与返回属性可直接采用；仅未确认项查对应官方资源页或 `GetResourceType`，并以其为准，摘录未覆盖时如实标注未确认，不推断。服务 API 文档与本地 SDK/包缓存不能替代 ROS 资源 schema；创建资源与只读查询资源的返回属性须分别核对。

1. 单资源上传纳管（无条件）→ [上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md) 的「输入约束与敏感数据」「参数绑定、命名与元信息取舍」「输出与条件化引用」。
2. 单开关条件化启用 `Certificate`（资源已固定、无沿用/新购分支、输出只读其 `CertId`）→ [按环境启用证书资源](knowledge://clouds/aliyun/products/cas/certificate-conditions.md) 的「开关参数与条件」＋上传专题的输入、参数、输出三节。
3. 多环境选路或同一输出名跨分支切换 ID → [按环境启用证书资源·选型前置判定与查阅路径](knowledge://clouds/aliyun/products/cas/certificate-conditions.md)；选路结论在该节即可得出，字段、参数或规格细节按其链接直达对应专题。
4. 新购规格 → [申请购买新证书](knowledge://clouds/aliyun/products/cas/certificate-order.md)。
5. 字段与元信息取舍（`Required`、`AssociationProperty`、参数与输出 `Label`、参数分组、`Default` 与 `NoEcho` 的表达、参数命名与类型）→ [上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md) 的「参数绑定、命名与元信息取舍」「输出与条件化引用」。

共享页仅用于本目录未覆盖的通用语法与结构细节；调用方明确字段约束优先于共享默认建议。参数元信息的官方语法另见 [ROS Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)：

- [产品知识导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：模板结构、条件部署、`DependsOn`、输出 `Label` 默认建议。
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：`AssociationProperty`、`NoEcho`、`Label`、参数分组。
