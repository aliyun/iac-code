# 查询实例下的表列表

本页覆盖 `DATASOURCE::OTS::Tables` 的使用决策、资源依赖与易错边界；字段以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-ots-tables)为准。

## 何时采用

盘点指定实例下已创建的数据表，或把表名列表输出给下游使用。该数据源只读：不创建、不修改、不删除实例与表。

## 依赖：实例必须真实存在

`Properties.InstanceName` 必填，须指向真实实例；官方 schema 未对其附加命名模式约束。两种来源：

- **已有实例**：实例名由调用方提供，可 `Ref` 已声明的 String 参数。
- **同栈创建的实例**：使用已核实的输出属性取实例名，形成 ROS 隐式依赖、保证实例创建后再查询。最短局部片段：

```json
"InstanceName": {"Fn::GetAtt": ["<实例逻辑ID>", "InstanceName"]}
```

新建实例没有任何数据表，查询结果为空属正常。需要业务表时，先通过控制台、API 或数据表管理资源建表（[数据表操作](https://help.aliyun.com/zh/tablestore/table-store-service/table-operations)），再执行查询。

## 查询范围与刷新决策

- `TableName` 可选：只关注特定表时提供表名；查询实例下全部表时省略。
- `RefreshOptions` 可选，控制资源栈更新时数据源的刷新策略，`AllowedValues` 为 `Always`、`Never`；`Never` 表示栈更新时不刷新数据源查询。默认值与 `Always` 的完整语义以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-ots-tables)为准；对栈更新时的刷新行为有明确要求时显式声明取值，不依赖默认值。

## 按环境启用或跳过查询

需要按环境开关启用或跳过查询时，把数据源资源与对应输出绑定到 `Conditions` 中已声明的条件；条件写法与函数语法见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。是否附加条件分支属于模板级选择，不构成产品限制。

## 输出

经 `Fn::GetAtt` 可用的输出属性（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-ots-tables)）：

- `TableNames`：表名列表，适合只需要名字的场景。
- `Tables`：表格详情列表，元素含 `TableName`（字符串）等字段，嵌套字段以官方 schema 为准。

二者是不同的输出属性，按用途选择，不得用近似字段名替代。

## 易错边界

- 查询结果取决于云端实例与表的真实状态；离线 JSON 解析与语法校验不能发现实例不存在或数据缺失，也不代表运行时查询成功。
- 引用同栈实例时不要假设 `Ref` 返回实例名，该判断见主入口「关键约束」。
