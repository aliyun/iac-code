# 管理订阅消费组

用 `ALIYUN::DTS::ConsumerGroup` 为数据订阅（变更跟踪）实例创建消费组，配置消费组名称、账号与密码，供下游订阅消费客户端接入订阅通道。前提是订阅实例已创建且运行状态为「正常」（[新增消费组操作文档](https://help.aliyun.com/zh/dts/user-guide/create-consumer-groups)）；本资源不创建订阅实例，实例可用 `ALIYUN::DTS::Instance`（`Type` 为 `SUBSCRIBE`）创建，见[创建 DTS 实例](knowledge://clouds/aliyun/products/dts/dts-provision-instance.md)。返回[数据传输服务 DTS 主入口](knowledge://clouds/aliyun/products/dts/dts.md)。

## 何时采用

- 订阅实例已经存在且处于正常运行状态，需要为下游客户端创建独立消费凭据。
- 同一个订阅实例需要多个消费组隔离消费位点或实现数据重复消费。
- 不适用于 `MIGRATION` 迁移实例或 `SYNC` 同步实例，也不用于创建订阅实例本身。

## 依赖与接线

`SubscriptionInstanceId` 为目标数据订阅实例 ID，须指向运行状态正常的订阅实例；只接受订阅（`SUBSCRIBE`）实例 ID，不要传迁移或同步实例 ID，也不要传任务 ID `JobId`。

- 同栈创建：订阅实例由本模板的 `ALIYUN::DTS::Instance` 创建时，用 `Fn::GetAtt` 取该实例的 `InstanceId` 作为 `SubscriptionInstanceId`，引用会建立隐式依赖，实例先创建：

```json
"SubscriptionInstanceId": { "Fn::GetAtt": ["<订阅实例逻辑ID>", "InstanceId"] }
```

- 复用栈外实例：先声明调用方提供的实例 ID 参数，再经 `Ref` 传入 `SubscriptionInstanceId`；此时无栈内依赖，实例存在性与运行状态由调用方确认。
- 两种方式都须等订阅任务已配置、启动并处于运行正常状态后再创建消费组。

## 输入约束

- `ConsumerGroupName`：消费组名称，最长 128 个字符，建议配置具有业务意义的名称。
- `ConsumerGroupUserName`：消费组账号，最长 16 个字符，由英文字母（大小写）、数字和下划线组成。
- `ConsumerGroupPassword`：消费组密码，长度 8–32 个字符，至少包含英文字母、数字、特殊字符中的两类。密码为敏感值，经设置 `NoEcho: true` 的 `String` 参数传入，避免在资源栈创建和查看时暴露。
- 必填口径：官方 ROS 属性表将 `ConsumerGroupPassword` 标为必填，其余三项在资源语法中列出但标为非必填；编排消费组时四项按业务输入全部传入，必填性以[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dts-consumergroup)为准。

## 输出与运行边界

- `Fn::GetAtt` 可取 `ConsumerGroupID`（消费组 ID）、`ConsumerGroupName`、`SubscriptionInstanceId`。输出名为 `ConsumerGroupID`（末尾 `ID` 全大写），不存在 `ConsumerGroupId` 写法；`ConsumerGroupName` 与 `SubscriptionInstanceId` 作为输出时是已创建资源的只读回显。
- 一个数据订阅实例最多创建 20 个消费组；创建多个消费组可实现数据重复消费。
- 一个消费组只能创建一个消费者，并通过该消费者执行数据消费。
- 待消费的单行数据超过 16 MB 时，可能导致消费客户端内存 OOM。
- DTS 增量数据采集模块或客户端切换时，可能导致数据重复。
- 下游消费逻辑应可重放或幂等，不要假设恰好一次投递。

## 容易踩的坑

- 订阅实例尚未运行正常就创建消费组。
- `Fn::GetAtt` 误写 `ConsumerGroupId`。
- 密码明文写在 `Properties` 中，而不是经 `NoEcho: true` 参数传入。
- 超过每个实例 20 个消费组的上限继续创建。

## 相关专题与来源

- [创建 DTS 实例](knowledge://clouds/aliyun/products/dts/dts-provision-instance.md)
- [查询迁移作业](knowledge://clouds/aliyun/products/dts/dts-query-migration-job.md)
- [`ALIYUN::DTS::ConsumerGroup` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dts-consumergroup)
- [新增消费组操作文档](https://help.aliyun.com/zh/dts/user-guide/create-consumer-groups)
