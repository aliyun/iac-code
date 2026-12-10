# 绑定 EAIS 到客户端实例

主参考：[弹性加速计算实例 EAIS](knowledge://clouds/aliyun/products/eais/eais.md)。本页覆盖 `ALIYUN::EAIS::ClientInstanceAttachment` 的绑定决策：何时采用、依赖什么、容易踩什么坑；字段以官方 [ALIYUN::EAIS::ClientInstanceAttachment](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eais-clientinstanceattachment) 为准。

## 何时采用

- 需要让某个 ECS 或 ECI 客户端实例使用 EAIS 加速能力，并希望堆栈管理这段关系时，用 `ALIYUN::EAIS::ClientInstanceAttachment`。
- 该资源只建立绑定：不创建 EAIS 实例，也不创建客户端实例。创建 EAIS 实例仍用 `ALIYUN::EAIS::Instance`；查询已有实例用 `DATASOURCE::EAIS::Instance`，见[创建与查询 EAIS 实例](knowledge://clouds/aliyun/products/eais/create-and-query-eais-instance.md)。
- EAIS 实例与客户端实例均已存在时，直接用两个已有 ID 绑定；EAIS 实例在同模板中新建时，先创建再绑定。

## 依赖与取值来源

- 必填输入均为 String，位于该资源 Properties 下：`ClientInstanceId` 为要绑定的 ECS 或 ECI 客户端实例 ID，`InstanceId` 为 EAIS 实例 ID。
- 复用已有实例时，两个 ID 可由调用方经已声明 String 参数提供，前提是实例已存在。
- 同栈串联时，`InstanceId` 用 `Fn::GetAtt` 引用同模板 `ALIYUN::EAIS::Instance` 的 `InstanceId` 输出，引用同时表达资源依赖。客户端实例是否同栈声明取决于模板对 ECS/ECI 资源的整体设计；如客户端实例同栈创建，先核对所用资源类型的输出属性与 `Ref` 语义，不要凭 EAIS 资源输出推断客户端实例 ID。
- 已核对 Schema 仅给出上述两个必填输入；其他可选属性与其他部署模式的条件必选项未展开，写入前先查官方资源 Schema，不要凭输出字段名或 API/SDK 参数推断 ROS 属性层级。

## 可用输出与易错边界

`Fn::GetAtt` 仅支持 `ClientInstanceId`、`InstanceId`、`VSwitchId` 三项，与 `ALIYUN::EAIS::Instance`、`DATASOURCE::EAIS::Instance` 的输出列表不同，不得混用。

- 官方 Schema 将 `VSwitchId` 列为输出，未列为输入；用 `Fn::GetAtt` 获取，不要写入 Properties。需要精确返回语义时查官方文档。
- 两个必填输入不能省略；不要把 `InstanceType`、`CreateWithNotebook`、`SecurityGroupId` 等 EAIS 创建属性移入绑定资源。
- 不要把 `ZoneId`、`JupyterUrl` 等实例或数据源输出套用到绑定资源。
- 条件部署只控制绑定资源是否创建，不改变必填要求；条件为真时两个 ID 仍须齐全且取值合法。通用条件写法见[ROS 模板指南](knowledge://clouds/aliyun/products/ros/ros-template.md)。
