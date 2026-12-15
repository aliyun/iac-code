# 日志转存迁移与既有 Bucket 保护

返回 [OSS 产品指南](knowledge://clouds/aliyun/products/oss/oss.md)。

## 何时采用

`ALIYUN::OSS::BucketLogging` 将访问日志转存关系作为独立 ROS 资源管理：源 Bucket 产生访问日志，目标日志 Bucket 保存日志对象，`TargetPrefix` 可按业务或环境区分日志前缀。它只管理日志转存配置，不替代 Bucket 本体。[BucketLogging schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucketlogging)

栈中业务 Bucket 已由 `ALIYUN::OSS::Bucket` 管理，新增或迁移日志配置且必须保持 Bucket 既有属性不变时，新增独立资源，不要为此改写 Bucket 的其他属性。新建 Bucket 时统一声明全部配置，仍可使用 Bucket 的 `LoggingConfiguration`；两种入口应明确唯一管理渠道，避免重复维护同一日志配置。既有属性说明见 [Bucket 创建与查询](knowledge://clouds/aliyun/products/oss/bucket-create-and-query.md)。

## 迁移与更新决策

- 建立转存：`Bucket`（string，必填）指定源 Bucket，`TargetBucket`（string，必填）指定保存访问日志的 Bucket。配置前准备源 Bucket 与具备日志写入授权的目标 Bucket；`LoggingRole` 是可选的日志记录授权角色，按既有授权方案决定是否配置，不是所有部署的必填依赖。
- 调整日志去向：`TargetBucket` 允许更新，但更新时仍是必填属性。`TargetPrefix`（string，可选）与 `LoggingRole`（string，可选）也允许更新；前者设置日志对象前缀且该元素可以为空，后者随授权方案调整，不要擅自补固定前缀或把可选角色当成必填。
- 更换源 Bucket：`Bucket` 不允许更新。修改尚未部署的模板声明与更新已部署实例是两回事；已部署资源不能把替换源 Bucket 引用视为原地换源，应单独评估资源变更方案。
- 保护既有资源：只调整日志目标、前缀或角色时，变更应限于对应 `BucketLogging`，不要连带改写业务 Bucket 的无关属性，也不要把同一配置再写回 `LoggingConfiguration`。

## 输出与资料

`Fn::GetAtt` 可获取 `TargetBucket`、`TargetPrefix`、`LoggingRole`，用于向栈输出或下游资源传递实际日志目标、前缀与授权角色。官方返回属性未列出源 Bucket 名称；下游需要源 Bucket 时沿用原有参数或 Bucket 引用，不要假定本资源提供 `Bucket` 输出。

属性细节与官方 YAML/JSON 示例见 [ALIYUN::OSS::BucketLogging schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucketlogging)。
