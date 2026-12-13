# 核对 ROS 资源 Schema

本页用于在字段约束未覆盖、取值只给出部分示例、版本差异或信息冲突时，确定官方查询入口和判断边界，避免把记忆、API/SDK 参数名或旧模板习惯误当成 ROS 资源 schema。

## 何时查询

- 需要确认某个 ROS 属性的必填性、类型、取值范围、长度、嵌套键名、输出属性或版本行为。
- 页面标注“未展开”“未给出”或“常见示例”的字段需要用于实际配置。
- 官方摘录、既有参考与目标模板要求出现冲突。
- 需要判断某项能力属于 ROS 资源编排，还是仅属于产品控制台/OpenAPI 能力。

## 查询入口

1. 先读[灵骏 EFLO 产品参考](knowledge://clouds/aliyun/products/eflo/eflo.md)和对应业务专题，避免重复推断已整理的依赖与边界。
2. 使用 ROS `GetResourceType` 查询目标 `ResourceType`，例如 `ALIYUN::Eflo::Cluster` 或 `ALIYUN::Eflo::Vcc`（[GetResourceType](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)）。
3. 需要确认资源类型是否存在或寻找相关资源时，使用 [ListResourceTypes](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-listresourcetypes)。
4. 灵骏业务定位、组网建议与产品能力查[智能计算灵骏简介](https://help.aliyun.com/zh/intelligent-computing-lingjun/what-is-lingjun-intelligent-calculation-service)；ROS 属性名、必填性、嵌套结构与输出以资源 schema 为准。

## 判断规则

- 先确认 `ResourceType` 完全一致（含大小写），再比较属性路径、类型、必填/可选、条件必填、互斥关系、允许值、范围、长度和输出清单。
- 摘录或样例只给出部分取值时，只能称“常见示例”并链接官方完整定义，不能写成完整枚举或校验白名单。
- API 或 SDK 参数名不能直接推断 ROS `Properties` 层级；同名字段在不同资源中的必填性和上限也要分别核对。
- 官方 schema 与产品文档表述不一致时，先区分能力域：ROS 资源能否编排以 schema 为准，产品是否提供能力以产品文档为准；仍无法判断时明确冲突，不擅自合并。
- 只把会影响选型、配置、依赖或排查结论的字段写入产品参考；纯属性罗列应链接官方 schema。
