# 开启所有防火墙开关

返回[云防火墙产品参考](knowledge://clouds/aliyun/products/cloudfw/cloudfw.md)。本专题整理 `ALIYUN::CLOUDFW::AllFwSwitch` 的实例来源、依赖与输出边界；字段全量定义见[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudfw-allfwswitch)。

## 何时采用

任务要求为云防火墙实例开启所有防火墙开关时采用，适合统一开启而不是逐个边界手动操作。目标实例可以由同栈 `ALIYUN::CLOUDFW::Instance` 创建，也可以是调用方已有的实例；本页不验证云端开关状态或防护效果。不要把它当作实例创建资源，也不要用它管理单个边界开关或地址簿内容。

## 实例来源与依赖

- **同栈创建**：`InstanceId` 用 `Fn::GetAtt` 取同栈实例的 `InstanceId` 输出，ROS 形成先实例、后开关的创建依赖：

```json
"InstanceId": { "Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"] }
```

- **复用已有实例**：写实例 ID 字面值，或经 `Ref` 引用已声明的 String 参数（参数由调用方提供时不设默认值）。此时栈内没有创建依赖，但实例必须已在云端存在。
- 官方资源文档未说明省略 `InstanceId` 时的目标选择规则；不要推断，需要该行为时查询官方文档。
- `InstanceId` 不是 `DATASOURCE::CLOUDFW::AddressBook` 的输出，不能从地址簿数据源取实例 ID。

## 更新与输出边界

- `InstanceId` 不支持更新；变更目标实例时的更新或替换行为以官方资源文档为准，本页不推断。
- 离线摘要未确认该资源的任何 `Fn::GetAtt` 输出。模板 Outputs 需要引用结果时，用 `Ref` 引用已声明的该资源：

```json
"Value": { "Ref": "<开关资源逻辑ID>" }
```

`Ref` 的具体返回内容官方摘要未说明，不要断言其语义；如后续版本新增输出属性，先查询官方 schema 再使用。若需要输出实例 ID，应引用同栈 `ALIYUN::CLOUDFW::Instance` 的 `InstanceId`。

## 易错边界

- `Ref` 与 `Fn::GetAtt` 的目标集合不同：前者可引用已声明参数或资源，后者只能取已声明资源的官方输出属性，详见主入口。
- `InstanceId` 在 schema 层面可选，是否提供按业务要求决定；每个资源仍显式写出 `Properties`。
- 条件部署属 ROS 通用能力，语法见 [ROS 模板能力](knowledge://clouds/aliyun/products/ros/ros-template.md)；是否启用由任务决定，不是本产品约束。

来源：[ALIYUN::CLOUDFW::AllFwSwitch 官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudfw-allfwswitch)。
