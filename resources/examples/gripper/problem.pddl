; Gripper problem: move two balls from rooma to roomb
(define (problem gripper-2balls)
  (:domain gripper)

  (:objects rooma roomb ball1 ball2 left right)

  (:init
    (room rooma) (room roomb)
    (ball ball1) (ball ball2)
    (gripper left) (gripper right)
    (at-robby rooma)
    (free left) (free right)
    (at ball1 rooma) (at ball2 rooma))

  (:goal (and (at ball1 roomb) (at ball2 roomb))))
