# 查询与复用已有流程（DATASOURCE::FNF::Flow）

本页覆盖只读查询已有流程时的接线、依赖顺序与刷新决策；在栈内新建流程见[创建与更新流程](knowledge://clouds/aliyun/products/fnf/flow-create.md)。

## 何时采用

- 复用控制台或其他栈已创建的流程，读取其标识、定义或执行角色作为输出或核对依据时采用；本资源只读，不创建、不修改流程。
- 同栈新建流程的标识直接取 `ALIYUN::FNF::Flow` 的 `Fn::GetAtt` 输出即可，无需数据源；确需读回 `Definition`、`RoleArn` 等服务端属性时才加数据源，并按下文建立先创建后查询的依赖。
- 多环境模板中，不新建流程的环境可仅保留数据源查询既有流程，按环境条件挂接资源与输出。

## 查询目标与接线（资源依赖）

- `FlowName` 必填，String；目标流程须已存在于同一阿里云账号、目标地域（[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-fnf-flow)），名称不存在时查询得不到结果；离线结构校验不检查目标流程是否真实存在。
- 常见取值方式：直接写流程名称字符串；`Ref` 引用已声明的 String 参数（查询栈外已有流程）；`Fn::GetAtt` 取同栈 `ALIYUN::FNF::Flow` 的 `Name` 输出（查询本栈新建的流程）。
- 先创建后查询：让 `FlowName` 经 `Fn::GetAtt` 引用流程资源的 `Name`，借助引用建立资源间依赖（ROS 通用机制），或显式声明 `DependsOn`；两个资源仅引用同一个参数不会建立依赖，查询可能早于创建。

局部片段（`MyFlow` 为可替换占位符，指本栈 `ALIYUN::FNF::Flow` 资源）：

```json
"Type": "DATASOURCE::FNF::Flow",
"Properties": {
  "FlowName": { "Fn::GetAtt": ["MyFlow", "Name"] }
}
```

## 刷新策略 RefreshOptions（操作决策）

- 可选，栈更新时数据源的刷新策略。[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-fnf-flow)给出：`Never`（默认值）更新栈时从不刷新数据源；`Always` 更新栈时始终刷新数据源。
- 需要在栈更新后读回流程最新的定义、角色等现状时选 `Always`；只要求一次性读取、不希望更新触发重新查询时保持默认 `Never`。不显式写入时按默认 `Never` 设计。

## 输出与易错边界

- `Fn::GetAtt` 可用输出：`CreateTime`、`Definition`、`Description`、`FlowId`、`FlowName`、`LastModifiedTime`、`RoleArn`、`Type`（官方数据源文档）。可用 `Definition`、`RoleArn` 输出核对既有流程的定义与执行角色。
- 两套输出属性名不可互换：资源侧 `Id`、`CreatedTime`、`Name` 对应数据源侧 `FlowId`、`CreateTime`、`FlowName`，拼写不同。`Fn::GetAtt` 的属性名必须按目标资源类型的输出列表逐一核对，写错侧会导致引用目标非法。
- 数据源输出含 `Type`（流程类型），但没有 `ExecutionMode`；不得对数据源使用 `Fn::GetAtt` 取 `ExecutionMode`。
- 输出引用示例（逻辑 ID 为占位示例）：`{"Fn::GetAtt": ["ExistingFlowQuery", "FlowId"]}`。
