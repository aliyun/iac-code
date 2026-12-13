# 事件总线 EventBridge 产品参考

事件总线 EventBridge 是阿里云提供的全托管 Serverless 事件数据服务，以标准化的 CloudEvents 1.0 协议在应用之间路由事件，用于构建松耦合、可扩展的事件驱动架构（EDA），并定位为 AI 原生时代的数据集成与处理中枢（[官方产品概述](https://help.aliyun.com/zh/eventbridge/product-overview/what-is-eventbridge)）。本入口面向阿里云 ROS 原生 JSON 模板中的 `ALIYUN::EventBridge::Rule` 与 `ALIYUN::EventBridge::Connection`；事件总线、事件流、事件仓等其他产品资源不在本入口展开，也不验证云端库存、权限、部署效果或运行时健康。

## 产品能力与核心选型

- 事件规则：在事件总线上按 `FilterPattern` 筛选事件，并可经 `ParamList` 转换后投递到 `Targets` 指定的一个或多个目标。字段约束、事件总线与目标依赖见[创建事件规则路由事件](knowledge://clouds/aliyun/products/eventbridge/rule-routing.md)。
- 连接配置：当投递目标需要专用网络连通或鉴权时，先声明 `Connection`，再在规则目标中关联；普通公网投递且无鉴权时不需要该资源。字段与敏感配置处理见[配置事件投递连接](knowledge://clouds/aliyun/products/eventbridge/connection-config.md)。
- 事件总线是规则的前置资源；本入口不展开总线资源本身，创建前应按官方资源目录核对。

## 关键操作判断

- 创建顺序为“事件总线 →（如需）连接配置 → 事件规则”。同栈创建时优先用 `Ref`/`Fn::GetAtt` 建立依赖，无法用引用表达时再用 `DependsOn`。
- 复用已有总线或连接时，不要重复创建同名资源；同栈创建时由当前模板统一管理生命周期。
- `FilterPattern`、`Targets`、`NetworkParameters`、`AuthParameters` 属于 map/list 结构，可用 `Type: Json` 的 ROS 参数整体传入，避免内联深层结构。
- 认证和网络参数可能包含敏感信息，优先由调用方通过参数传入并按需设置 `NoEcho: true`，不要在模板中固化明文。
- 条件化创建资源时，引用该资源的 `Outputs` 也应携带相同 `Condition`，避免条件不成立时引用未创建的资源。
- `Rule` 与 `Connection` 的 `Fn::GetAtt` 输出集合不同，不能跨资源混用；具体输出清单见对应专题。

## 相关导航

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)
- [产品知识导航](knowledge://clouds/aliyun/products/index.md)

## 官方资料

- [产品概述](https://help.aliyun.com/zh/eventbridge/product-overview/what-is-eventbridge)
- [事件总线产品文档](https://help.aliyun.com/zh/eventbridge/)
- [`ALIYUN::EventBridge::Rule` 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-rule#concept-d3f5f14)
- [`ALIYUN::EventBridge::Connection` 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-connection)
