# ROS 与 CI/CD 流水线集成

用 Jenkins、GitLab CI 或 GitHub Actions 管理环境时，流水线负责选择目标、审批和串行执行，ROS 按模板管理资源依赖和生命周期。把共享网络、长期数据和可随项目回收的资源按生命周期分栈，用栈输出传递资源 ID。

## 从构建参数到资源栈

- 模板随代码管理，各环境单独保存参数。将构建输入映射到模板声明的 `Parameters`，例如把环境选项映射到实例规格。动作、目标账号、地域和栈标识由流水线控制，不能直接拼接用户输入执行命令。CLI 的参数编号见[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 用受控的临时身份按环境和动作授权。固定本次构建的模板版本与参数快照，密钥从凭据服务获取，日志、审批和构建产物中不展示明文。
- CI/CD 部署、更新和销毁前，按账号、地域、项目和环境锁定目标。优先使用已记录的 `StackId`。按栈名查询时，从 `Stacks` 中按 `StackName` 精确匹配并取 `StackId`。仅查询成功且确无匹配时才可新建。查询失败、结果不唯一或有操作进行中时停止。查询接口为 [ListStacks](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-liststacks)（阿里云 CLI 传 `--StackName.1`）。

## 区分部署、更新与回收

- 部署前用 [ValidateTemplate](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-validatetemplate) 校验模板，再用相同参数调用 [PreviewStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-previewstack)。新环境用 `StackName` 预览创建，已有栈用 `StackId` 预览更新，两者互斥。审批时列明新增、替换和删除的资源。
- 部署（deploy）只在确认目标不存在且允许新建时调用 [CreateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createstack) 并记录返回的 `StackId`。已有目标按 ID 调用 [UpdateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack)，更新失败不回退到创建。查询、更新和删除已有栈时，`GetStack`、`UpdateStack` 和 `DeleteStack` 都要传 `--RegionId` 和 `--StackId`，栈名不能替代 ID。
- 销毁（destroy）先核对目标栈 ID、关联影响、删除保护、备份和保留策略。仅清理部分资源时，预览并审批对应模板变更后更新栈。确认整栈回收才用 [DeleteStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-deletestack) 删除已审批的 `StackId`。目标不存在则结束，禁止转入部署。

## 流水线脚本

- 在 CI/CD 脚本中先单独查栈，例如 `result=$(aliyun ros ListStacks --RegionId "$REGION" --StackName.1 "$STACK_NAME") || exit 1`，成功后再解析结果，解析失败也要停止。直接用 `ListStacks | jq` 可能掩盖查询失败。用 `if/else` 区分更新和创建，`条件 && 更新 || 创建` 会在更新失败时误走创建。
- Jenkins 的 Groovy 局部变量不会自动传给 `sh`。通过 `env`、[withEnv](https://www.jenkins.io/doc/pipeline/steps/workflow-basic-steps/#withenv-set-environment-variables) 或文件将 `StackId` 传给 Shell。

## 审批与执行

- 部署和销毁可分成独立任务，每个任务只暴露已实现的动作。共用流水线时按动作互斥分支，每个分支先确认目标和变更，再执行对应写操作。未知动作、审批拒绝或超时都应终止，分支结束后不再无条件执行写操作。
- Jenkinsfile 的 [when](https://www.jenkins.io/doc/book/pipeline/syntax/#when) 只控制所在阶段。把 [input](https://www.jenkins.io/doc/pipeline/steps/pipeline-input-step/) 步骤与对应写操作放在同一受控分支，或对审批和执行阶段应用相同条件。按动作调用对应脚本，或显式传入动作并在脚本内分流。仅判断“非预览”就执行部署，会让销毁也进入创建或更新分支。逐项代入动作检查实际命令，确认跳过审批时也跳过对应写操作。
- 审批后若目标或输入已变化，重新预览并审批。调用支持幂等的接口时，同一请求重试复用 [ClientToken](https://help.aliyun.com/zh/ros/developer-reference/ensure-idempotence)，不同操作生成新值。
- 请求受理后按栈 ID 用 [GetStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getstack) 跟踪状态，设置等待上限。确认对应操作成功后再向下游传递输出，失败时记录 `StatusReason` 和相关栈事件，超时先查明状态再决定是否重试。
