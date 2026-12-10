# 查询 Lindorm 实例：复用已有资源与同栈依赖

## 何时采用

需要复用已有实例（栈外已建或同栈先建）的信息时使用 `DATASOURCE::Lindorm::Instances`。它只读查询，不创建、不修改实例；新建实例见[创建 Lindorm 实例](knowledge://clouds/aliyun/products/lindorm/create-instance.md)。属性与输出的完整定义见[数据源资源 schema](https://help.aliyun.com/zh/ros/developer-reference/alibaba-cloud-data-source-resource-lindorm-instances)。

## 查询方式选择

所有查询属性均为可选过滤条件，位于 `Properties` 下，按需组合；不填条件时的默认行为以官方文档为准。

- **按 ID 精确查询**：输入属性 `InstanceIds`（列表，最多 20 项）。
- **按名称模糊查询**：`QueryStr`（实例名称关键字，模糊搜索，不是按 ID 查询）；可经 `Ref` 引用 String 参数由调用方传入。
- **按实例类型**：`ServiceType`，schema AllowedValues 为 `lindorm`、`lindorm_multizone`、`serverless_lindorm`、`lindorm_standalone`、`lts`。
- **按引擎能力**：`SupportEngine`（integer），官方描述给出 1=搜索引擎、2=时序引擎、4=宽表引擎；以上只是常见取值，完整取值与组合规则以官方 schema 为准，使用前核对，不要当作完整枚举。
- **按资源组 / 标签**：`ResourceGroupId`；`Tags` 最多 5 项，列表项结构须核对官方 schema。

## 栈更新刷新策略

- `RefreshOptions` 取 `Always`（栈更新时刷新数据源）或 `Never`（更新时不刷新）；完整语义以官方文档为准。复用长期存在的实例时，按是否需要最新数据选择。

## 资源依赖

- **查询同栈创建的实例**：把实例输出 `InstanceId` 传入 `InstanceIds`（`Fn::GetAtt` 引用即建立隐式依赖），也可用 `DependsOn` 显式声明，确保查询在创建完成后执行。最短局部片段（占位符替换为实际逻辑 ID）：

```json
"Properties": {
  "InstanceIds": [{ "Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"] }]
}
```

- **查询栈外已有实例**：直接给定已知实例 ID 列表或名称关键词，不需要对实例资源的依赖。
- **按参数启用/跳过查询**：可用 ROS `Conditions` 控制是否创建数据源；数据源资源与引用其结果的所有输出必须关联同一 `Condition`，避免输出引用被跳过、未创建的资源。条件函数与资源、输出的关联写法见官方 [Conditions 语法文档](https://help.aliyun.com/zh/ros/user-guide/conditions)。

## 输出与易错边界

- 输出属性（`Fn::GetAtt`）：`InstanceIds`（查询到的实例 ID 列表）、`Instances`（实例详情列表）。`Instances` 的嵌套字段结构以官方 schema 为准，需要时查证，不得凭字段名推断层级。
- **同名不同层级**：输入属性 `InstanceIds`（`Properties` 下，按 ID 过滤）与输出属性 `InstanceIds`（经 `Fn::GetAtt` 获取的查询结果）同名但含义不同，勿混用。
- 按名称模糊查询的结果同样经输出属性 `InstanceIds`/`Instances` 获取；按 ID 查询必须用输入 `InstanceIds`，不要把 `QueryStr` 当作 ID 过滤。
- 过滤条件全部可选，但组合过宽会返回非预期实例。
- 同栈查询未建立依赖时，查询可能先于实例创建完成而返回空结果。
- 查询结果是运行时取值；离线校验只能核对结构与引用表达式，不能确认目标实例存在或权限可用。
