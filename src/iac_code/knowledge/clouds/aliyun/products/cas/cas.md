# SSL 证书（CAS）

阿里云 SSL 证书（SSL Certificates，产品代码 cas）用于申请、签发、上传和统一管理 SSL/TLS 证书，为网站与云上服务启用 HTTPS。ROS 提供两条相互独立的资源路径：把已有证书上传纳管（`ALIYUN::CAS::Certificate`），或向 CA 申请购买新证书（`ALIYUN::CAS::Order`）。

## 核心选型

- 已持有证书内容与私钥（PEM）、只需云上统一管理：用 `ALIYUN::CAS::Certificate` 首次上传纳管一组材料；全部属性不允许更新，到期续期或私钥轮换不能靠改参数原地生效，沿用既有证书还是以新名称新建、下游引用与条件化输出如何切换的判定见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)，官方定义见 [ALIYUN::CAS::Certificate](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-certificate#concept-xsc-jmm-4fb)。
- 需要新签发证书：用 `ALIYUN::CAS::Order` 下单，必填 `CertBrand`（品牌）、`CertType`（验证类型）。品牌枚举、域名数量、服务时长、配套服务与输出边界见[申请购买新证书](knowledge://clouds/aliyun/products/cas/certificate-order.md)，官方定义见 [ALIYUN::CAS::Order](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-order)。
- 两条路径互不依赖：`Certificate` 纳管已有材料，不消费 `Order` 的返回值；官方文档未定义两者间的直接属性依赖，不得臆造跨资源 `Fn::GetAtt`。可在同一模板并列声明；无依赖时可并行创建，需要执行顺序时用 `DependsOn` 或引用关系表达。
- CAS 的 ROS 资源目录不止上述两种类型，其他资源以官方 ROS 资源目录为准。

## 关键约束

- 两种资源的属性均为 `Properties` 下的平级字段，无嵌套配置对象；不得凭 API/SDK 参数名推断 ROS 层级。
- 可选能力仅在有明确需求时启用，不主动补齐默认值；需求明确指定的规格应显式写入对应属性，即使与服务默认值相同，避免默认值调整引起意外变更。
- 模板字段范围以调用方明确约束为准；共享最佳实践中的可选元信息（如输出 `Label`）不得当作必填字段额外添加。证书 ID 输出与字段边界见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)的输出小节。

## 专题导航

- [上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)：输入约束、参数绑定与命名、私钥 `NoEcho`、`AssociationProperty` 取舍、`CertId` 输出、续期与私钥轮换判定。
- [按环境启用证书资源](knowledge://clouds/aliyun/products/cas/certificate-conditions.md)：环境开关、条件化创建、续期/轮换时的分支与条件化输出切换。
- [申请购买新证书](knowledge://clouds/aliyun/products/cas/certificate-order.md)：品牌与验证类型、域名覆盖、服务时长、配套服务与输出边界。

## 字段核对与共享规范

- 资源类型、必填与可选属性、属性类型、返回属性、允许更新与否以对应 ROS 资源页或 `GetResourceType` 为准；已提供的官方摘录可直接作为依据。服务 API 文档与本地 SDK/包缓存不能替代 ROS 资源 schema；创建资源与只读查询资源的返回属性分别核对。未覆盖或标注未确认的字段如实标注未确认，不得猜测。
- 参数元信息查 [ROS Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。共享页默认建议不得覆盖调用方明确约束：
  - [产品知识导航](knowledge://clouds/aliyun/products/index.md)
  - [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：模板结构、条件部署、`DependsOn`、输出 `Label` 默认建议。
  - [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：`AssociationProperty`、`NoEcho`、`Label`、参数分组。
